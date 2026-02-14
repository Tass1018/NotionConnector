# Notion Connector 

A lightweight, safe, and transparent Python package for interacting with the Notion API (v2025-09-03).

## Features
- **Lightweight**: Built on `requests`, no heavy dependencies.
- **Safe**: 
  - Validates payloads against common errors (e.g. malformed UUIDs, incorrect rich text format).
  - Enforces Notion's block limits (max 100 children per request).
- **Smart**:
  - **Auto-resolves `database_id`**: Automatically fetches the required `data_source_id` for queries so you can keep using your existing database IDs.
  - **Human-readable Errors**: Translates cryptic API error codes into actionable messages.
- **Robust Logging**: detailed logs to `notion_connector.log` and console.

## Installation

Clone this repository and install dependencies:

```bash
pip install requests
```

## Quick Start

1. **Set your API Key**:
   ```bash
   export NOTION_API_KEY="secret_..."
   ```

2. **Run the Example**:
   ```bash
   python usage_example.py
   ```

## Usage

```python
from notion_connector import NotionConnector
import os

client = NotionConnector(api_key=os.environ["NOTION_API_KEY"])

# Find records in a database (safe to use database_id!)
results = client.find("your-database-id")

# Create a new page
client.compose(
    parent={"database_id": "your-database-id"},
    properties={
        "Name": {"title": [{"text": {"content": "New Page"}}]},
    }
)
```

## API Methods

- `find(database_id, filter, sorts)`: Query a database (via data source).
- `inspect(page_id)`: Get metadata for a page.
- `read(page_id)`: Get blocks/content of a page.
- `compose(parent, properties, children)`: Create a page.
- `revise(page_id, properties)`: Update page properties.
- `append(block_id, children)`: Add content to a page/block.
- `craft_db(parent_page_id, title, properties)`: Create a database.
- `tune_db(database_id, title, properties)`: Update a database.

## Compatibility
Fully compatible with **Notion API version 2025-09-03**.

## License
MIT
