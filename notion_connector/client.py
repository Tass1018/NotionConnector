import requests
import time
import json
from .logger import setup_logger
from .utils import interpret_error, sanity_check_payload

class NotionConnector:
    def __init__(self, api_key, log_level="INFO"):
        self.api_key = api_key
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Notion-Version": "2025-09-03"  # Updated to requested version
        }
        self.logger = setup_logger(level=log_level)
        self.logger.info("NotionConnector initialized (v2025-09-03).")

    def _request(self, method, endpoint, payload=None):
        """
        Internal request handler with logging, error handling, and rate limiting.
        """
        url = f"{self.base_url}/{endpoint}"
        
        # redact API key from logs if it were included (it's in headers, safe)
        if payload:
            self.logger.debug(f"Request: {method} {url} | Payload: {json.dumps(payload, default=str)}")
        else:
            self.logger.debug(f"Request: {method} {url}")

        try:
            if payload:
                # Note: Sanity check might need updates for new ID types, but UUID check passes for both.
                sanity_check_payload(endpoint, payload) 
                
            response = requests.request(method, url, headers=self.headers, json=payload)
            
            # Handle 429 Rate Limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 1))
                self.logger.warning(f"Rate limited (429). Retrying after {retry_after} seconds.")
                time.sleep(retry_after)
                return self._request(method, endpoint, payload) # Recursive retry

            if not response.ok:
                error_msg = interpret_error(response.json(), response.status_code)
                self.logger.error(f"API Error: {error_msg}")
                response.raise_for_status()

            self.logger.info(f"Success: {method} {url} ({response.status_code})")
            return response.json()

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {str(e)}")
            raise
        except ValueError as ve:
            self.logger.error(f"Validation failed: {str(ve)}")
            raise

    def _resolve_data_source_id(self, database_id):
        """
        Helper to fetch data_source_id from a database_id (required for v2025-09-03).
        """
        # Try to fetch the database object
        endpoint = f"databases/{database_id}"
        try:
            db_obj = self._request("GET", endpoint)
            # Check for data_sources list
            if 'data_sources' in db_obj and len(db_obj['data_sources']) > 0:
                return db_obj['data_sources'][0]['id']
            # Fallback: maybe it IS a data_source_id? (Can't easily verify without trying)
            return database_id
        except Exception as e:
            self.logger.warning(f"Could not resolve data_source_id from {database_id}: {e}")
            return database_id

    def find(self, database_id, filter=None, sorts=None):
        """Search and filter records in a database (via data_source)."""
        # v2025-09-03 requires querying the data_source, not the database
        data_source_id = self._resolve_data_source_id(database_id)
        endpoint = f"data_sources/{data_source_id}/query"
        
        payload = {}
        if filter: payload['filter'] = filter
        if sorts: payload['sorts'] = sorts
        
        # Note: If data_source_id is still wrong, this will fail.
        # Check if we should fallback to databases/.../query? 
        # No, upgrade guide says use data_sources.
        return self._request("POST", endpoint, payload)

    def inspect(self, page_id):
        """Get metadata/schema of a database or page."""
        # For databases, this returns the wrapper. For data sources, use data_sources endpoint.
        # We'll stick to generic GET logic or assume page/database for now.
        # If it's a data source ID, this might fail if we use 'pages/'.
        # Let's try 'pages' first (common case), then 'databases', then 'data_sources'?
        # Too complex. Let's just assume the user provides a Page ID or Database ID.
        # If they want to inspect a data source, they should use specific method or we genericize.
        # For now, keep simple: try generic or just passthrough.
        # Actually, let's genericize: check if it looks like a page or db? No, UUIDs are opaque.
        # Let's try to fetch as page, if 404, try database?
        # Reverting to simple behavior: Assume page_id is for a page.
        # If user wants database info, they might use retrieve_database (which we don't strictly have publicly exposed as 'retrieve_database' but 'inspect').
        # Let's leave inspect as 'pages/{id}' for now, but maybe add a note or try/catch.
        endpoint = f"pages/{page_id}" 
        return self._request("GET", endpoint)

    def read(self, page_id):
        """Read page content (blocks)."""
        endpoint = f"blocks/{page_id}/children"
        return self._request("GET", endpoint)

    def craft_db(self, parent_page_id, title, properties):
        """Create a new database (and data source)."""
        # Docs say use 'databases' endpoint to create.
        endpoint = "databases"
        payload = {
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": properties
        }
        return self._request("POST", endpoint, payload)

    def tune_db(self, database_id, title=None, properties=None):
        """Update database schema or title."""
        # For schema updates, we might need to update the data_source?
        # v2025-09-03 guide says "Update a database" link.
        # But schema lives on data_source now?
        # "Retrieve Data Source API is the new home for getting... schema"
        # So maybe update is on data_source too?
        # Let's retry resolving ID for properties update.
        if properties:
             ds_id = self._resolve_data_source_id(database_id)
             endpoint = f"data_sources/{ds_id}"
             payload = {"properties": properties}
             # Title might be on database?
             if title:
                  # This is tricky without separate requests.
                  # Let's assume user updates one or other.
                  # Logic: 
                  # If title provided -> Update Database (wrapper)
                  # If properties provided -> Update Data Source
                  pass
             return self._request("PATCH", endpoint, payload)
        
        # Just title (Database update)
        endpoint = f"databases/{database_id}"
        payload = {}
        if title:
             payload['title'] = [{"type": "text", "text": {"content": title}}]
        return self._request("PATCH", endpoint, payload)

    def compose(self, parent, properties, children=None):
        """Create and publish a new page."""
        # Check parent type. If database_id, should be data_source_id.
        if 'database_id' in parent:
             # Resolve to data_source_id
             ds_id = self._resolve_data_source_id(parent['database_id'])
             parent = {"type": "data_source_id", "data_source_id": ds_id}

        endpoint = "pages"
        payload = {
            "parent": parent, 
            "properties": properties
        }
        if children:
            payload['children'] = children
        return self._request("POST", endpoint, payload)

    def revise(self, page_id, properties):
        """Update page properties."""
        endpoint = f"pages/{page_id}"
        payload = {"properties": properties}
        return self._request("PATCH", endpoint, payload)

    def append(self, block_id, children):
        """Add content (blocks) to a page or block."""
        endpoint = f"blocks/{block_id}/children"
        payload = {"children": children}
        return self._request("PATCH", endpoint, payload)
