import re
import json
from uuid import UUID

def interpret_error(response_data, status_code):
    """
    Translates Notion API error codes into human-readable messages.
    """
    error_code = response_data.get('code', 'unknown_error')
    message = response_data.get('message', 'No details provided.')

    if status_code == 400:
        if error_code == 'validation_error':
             return f"Invalid request (400): {message}. Check property types and structure."
        return f"Bad Request (400): {message}"
    elif status_code == 401:
        return "Unauthorized (401): Invalid API key. Please check your credentials."
    elif status_code == 403:
        return "Forbidden (403): The bot does not have access to this resource. Please share the page/database with the integration."
    elif status_code == 404:
        return f"Not Found (404): Resource not found. {message}"
    elif status_code == 409:
        return f"Conflict (409): {message}"
    elif status_code == 429:
        return "Rate Limited (429): Adding delay before retrying."
    elif status_code >= 500:
        return "Server Error (5xx): Notion is currently experiencing issues. Try again later."
    
    return f"Error ({status_code}): {error_code} - {message}"

def is_valid_uuid(val):
    try:
        UUID(str(val))
        return True
    except ValueError:
        return False

def sanity_check_payload(endpoint, payload):
    """
    Validates payload structure to catch common LLM hallucination errors.
    Raises ValueError if checks fail.
    """
    
    # 1. UUID Validation for top-level IDs in payload if they exist
    # (Note: endpoint usually contains the ID, but payload might have parent/relationship IDs)
    if 'parent' in payload:
        parent = payload['parent']
        if 'page_id' in parent and not is_valid_uuid(parent['page_id']):
             raise ValueError(f"Invalid UUID for parent.page_id: {parent['page_id']}")
        if 'database_id' in parent and not is_valid_uuid(parent['database_id']):
             raise ValueError(f"Invalid UUID for parent.database_id: {parent['database_id']}")

    # 2. Block Children Limits
    if 'children' in payload:
        children = payload['children']
        if not isinstance(children, list):
             raise ValueError("'children' must be a list of block objects.")
        if len(children) > 100:
             raise ValueError(f"Too many blocks in one request: {len(children)}. Notion limit is 100. Split into multiple requests.")
        
        # Check depth (basic check for recursion)
        for block in children:
            if 'children' in block: # nesting level 1
                for sub_block in block['children']:
                    if 'children' in sub_block: # nesting level 2 (max for append is often limited)
                         # Strict check: Notion often rejects deep nesting in one go
                         pass 

    # 3. Property Structure strictness (Common LLM error: sending string instead of rich_text object)
    if 'properties' in payload:
        props = payload['properties']
        for prop_name, prop_val in props.items():
            # Check for "lazy" rich_text
            # If the key suggests text (title, rich_text), validation is complex as keys vary (title vs Name vs Description)
            # But if the value is a raw string, it's almost certainly wrong for a property value (unless it's a select? No, select is object too)
            # Most Notion properties are objects or lists.
            # Exceptions: checkbox (bool), number (int/float), url (string), email (string), phone_number (string)
            
            # Heuristic: If it looks like a rich_text structure but is a string
            if isinstance(prop_val, str):
                # Valid string properties: url, email, phone_number, created_by... wait, created_by is read-only.
                # If the user tries to set a Title or Rich Text as string, it fails. 
                # We can't know the schema easily here without querying, but we can warn on common patterns.
                pass 
                
            # Check for keys that MUST be lists
            if isinstance(prop_val, dict):
                if 'rich_text' in prop_val and isinstance(prop_val['rich_text'], str):
                     raise ValueError(f"Property '{prop_name}' has invalid 'rich_text' format. It must be a list of text objects, not a string.")
                if 'title' in prop_val and isinstance(prop_val['title'], str):
                     raise ValueError(f"Property '{prop_name}' has invalid 'title' format. It must be a list of text objects, not a string.")

    # 4. Filter logic (Common hallucination: using SQL syntax or 'contains' without property wrapper)
    if 'filter' in payload:
        # Basic check: filter must be dict (or list for compound)
        # LLMs sometimes send string "status = 'Done'"
        if isinstance(payload['filter'], str):
             raise ValueError("Invalid filter format. Notion filters must be JSON objects, not SQL-like strings.")

    return True
