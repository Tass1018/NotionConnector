import unittest
from notion_connector.utils import sanity_check_payload

class TestSanityChecks(unittest.TestCase):
    def test_valid_uuid(self):
        payload = {"parent": {"page_id": "d135e293-7e23-4414-874b-8f0a0c0e3e29"}}
        self.assertTrue(sanity_check_payload("test", payload))

    def test_invalid_uuid(self):
        payload = {"parent": {"page_id": "short-id"}} # Common LLM mistake
        with self.assertRaises(ValueError):
            sanity_check_payload("test", payload)

    def test_children_limit(self):
        # 101 blocks
        children = [{"object": "block"}] * 101
        payload = {"children": children}
        with self.assertRaises(ValueError):
            sanity_check_payload("test", payload)

    def test_rich_text_format(self):
        # Invalid string format for rich_text property
        payload = {
            "properties": {
                "Description": {"rich_text": "This is wrong"}
            }
        }
        with self.assertRaises(ValueError):
            sanity_check_payload("test", payload)
            
    def test_title_format(self):
        # Invalid string format for title property
        payload = {
            "properties": {
                "Name": {"title": "This is also wrong"}
            }
        }
        with self.assertRaises(ValueError):
            sanity_check_payload("test", payload)

if __name__ == '__main__':
    unittest.main()
