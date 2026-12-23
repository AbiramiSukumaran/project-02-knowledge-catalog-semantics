import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "infra" / "04_setup_glossary_and_templates.py"
SPEC = importlib.util.spec_from_file_location("glossary_setup", SCRIPT)
glossary_setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(glossary_setup)

OPERATION_NAME = "projects/test-project/locations/us-central1/operations/create-glossary"
PENDING = {"name": OPERATION_NAME, "done": False}
SUCCESS = {"name": OPERATION_NAME, "done": True}


class GlossarySetupTests(unittest.TestCase):
    @patch.object(glossary_setup.time, "sleep")
    @patch.object(glossary_setup, "get_access_token", return_value="test-token")
    @patch.object(glossary_setup, "load_dotenv")
    def test_categories_wait_for_glossary_creation(self, _dotenv, _access_token, _sleep):
        calls = []

        def fake_api(method, url, token, payload=None):
            calls.append((method, url))
            if method == "GET":
                return PENDING if len(calls) == 2 else SUCCESS
            if "glossaryId=" in url:
                return PENDING
            return {"name": "child-resource"}

        with patch.dict(glossary_setup.os.environ, {"PROJECT_ID": "test-project"}, clear=True):
            with patch.object(glossary_setup, "api_call", side_effect=fake_api):
                glossary_setup.main()

        operation_url = f"{glossary_setup.DATAPLEX_API}/{OPERATION_NAME}"
        self.assertEqual(calls[1:3], [("GET", operation_url), ("GET", operation_url)])
        self.assertIn("/categories?categoryId=", calls[3][1])
        self.assertEqual([method for method, _ in calls[3:]], ["POST"] * 6)

    def test_operation_error_is_reported_before_children_are_created(self):
        failed = {"name": OPERATION_NAME, "done": True, "error": {"message": "Creation denied"}}
        with self.assertRaisesRegex(RuntimeError, "Creation denied"):
            glossary_setup.wait_for_glossary_creation(failed, "test-token")

    @patch.object(glossary_setup, "api_call")
    def test_existing_glossary_does_not_require_polling(self, api_call):
        glossary_setup.wait_for_glossary_creation({"status": "already_exists"}, "test-token")
        api_call.assert_not_called()

    @patch.object(glossary_setup.time, "monotonic", side_effect=[0, 121])
    def test_polling_stops_at_the_deadline(self, _monotonic):
        with self.assertRaisesRegex(TimeoutError, OPERATION_NAME):
            glossary_setup.wait_for_glossary_creation(PENDING, "test-token")


if __name__ == "__main__":
    unittest.main()
