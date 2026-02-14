from notion_connector import NotionConnector
import os
import json

def main():
    # 1. Initialize
    api_key = os.getenv("NOTION_API_KEY")
    if not api_key:
        print("Please set NOTION_API_KEY environment variable.")
        return

    client = NotionConnector(api_key=api_key)

    # 2. Example: Find a database (if you have one)
    # This ID must be real or shared with integration, otherwise 404
    # database_id = "your-database-id" 
    
    # 3. Example: Inspect a page (if you have one)
    # page_id = "your-page-id"

    # print("--- Sanity Check Demo ---")
    # try:
    #     client.craft_db("invalid-uuid", "Title", {})
    # except ValueError as e:
    #     print(f"Caught expected error: {e}")

    print("Connector initialized successfully.")
    # To test real calls, uncomment below with valid IDs
    # results = client.find(database_id)
    # print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
