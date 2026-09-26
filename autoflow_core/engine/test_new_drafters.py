"""Unit tests for new engine drafter modules.

Tests the 5 new drafters:
- wdd_drafter.py
- qbr_drafter.py
- educate_drafter.py
- golive_auditor.py
- brw_to_mapping.py
"""

import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add engine to path so imports work
sys.path.insert(0, str(Path(__file__).parent))


class TestWDDDrafter(unittest.TestCase):
    """Test Workflow Design Document drafter."""

    def test_template_exists(self):
        """Check WDD template file exists."""
        try:
            from wdd_drafter import WDD_TEMPLATE_PATH
            self.assertTrue(WDD_TEMPLATE_PATH.exists(), "WDD template not found")
        except ImportError:
            self.fail("wdd_drafter import failed")

    def test_load_template(self):
        """Test loading WDD template."""
        try:
            from wdd_drafter import load_template
            template = load_template()
            self.assertIsInstance(template, str)
            self.assertGreater(len(template), 100)
            self.assertIn("Workflow Design Document", template)
        except Exception as e:
            self.fail(f"load_template failed: {e}")

    def test_load_brw_json(self):
        """Test loading BRW JSON with mock data."""
        try:
            from wdd_drafter import load_brw_json
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                mock_brw = {"client": "TEST", "pbucs": [{"id": "1.1", "name": "Test"}]}
                json.dump(mock_brw, f)
                f.flush()
                loaded = load_brw_json(f.name)
                self.assertEqual(loaded["client"], "TEST")
                Path(f.name).unlink()
        except Exception as e:
            self.fail(f"load_brw_json failed: {e}")


class TestQBRDrafter(unittest.TestCase):
    """Test Quarterly Business Review drafter."""

    def test_qbr_template_exists(self):
        """Check QBR template is defined."""
        try:
            from qbr_drafter import QBR_TEMPLATE
            self.assertIsInstance(QBR_TEMPLATE, str)
            self.assertIn("Business Review", QBR_TEMPLATE)
        except ImportError:
            self.fail("qbr_drafter import failed")

    def test_qbr_template_placeholders(self):
        """Check QBR template has required placeholders."""
        try:
            from qbr_drafter import QBR_TEMPLATE
            required = ["client_name", "q", "year", "date", "tucs_added", "health_score"]
            for placeholder in required:
                self.assertIn(f"{{{placeholder}}}", QBR_TEMPLATE,
                             f"Missing placeholder: {placeholder}")
        except Exception as e:
            self.fail(f"QBR template check failed: {e}")


class TestEducateDrafter(unittest.TestCase):
    """Test Educate phase drafter."""

    def test_educate_templates_exist(self):
        """Check educate drafter templates are defined."""
        try:
            from educate_drafter import TRAINING_TEMPLATE, OPS_GUIDE_TEMPLATE
            self.assertIsInstance(TRAINING_TEMPLATE, str)
            self.assertIsInstance(OPS_GUIDE_TEMPLATE, str)
            self.assertGreater(len(TRAINING_TEMPLATE), 50)
            self.assertGreater(len(OPS_GUIDE_TEMPLATE), 50)
        except ImportError:
            self.fail("educate_drafter import failed")

    def test_training_template_placeholders(self):
        """Check training template has required fields."""
        try:
            from educate_drafter import TRAINING_TEMPLATE
            required = ["client_name", "date", "per_tuc"]
            for placeholder in required:
                self.assertIn(f"{{{placeholder}}}", TRAINING_TEMPLATE)
        except Exception as e:
            self.fail(f"Training template check failed: {e}")


class TestGoLiveAuditor(unittest.TestCase):
    """Test go-live auditor."""

    def test_checklist_items_defined(self):
        """Check go-live checklist is defined."""
        try:
            from golive_auditor import CHECKLIST_ITEMS
            self.assertIsInstance(CHECKLIST_ITEMS, list)
            self.assertGreater(len(CHECKLIST_ITEMS), 0)
            # Each item should be a tuple (key, description)
            for item in CHECKLIST_ITEMS:
                self.assertIsInstance(item, tuple)
                self.assertEqual(len(item), 2)
        except ImportError:
            self.fail("golive_auditor import failed")

    def test_headers_generation(self):
        """Test API header generation."""
        try:
            from golive_auditor import _headers
            with patch.dict('os.environ', {'N8N_API_KEY': 'test_key'}):
                headers = _headers()
                self.assertIn('X-N8N-API-KEY', headers)
                self.assertIn('Content-Type', headers)
        except Exception as e:
            self.fail(f"Header generation failed: {e}")

    def test_fetch_workflows_mock(self):
        """Test fetch_workflows with mock response."""
        try:
            from golive_auditor import fetch_workflows
            with patch('golive_auditor.requests.get') as mock_get:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"data": [{"id": "wf1", "name": "Test"}]}
                mock_get.return_value = mock_response

                with patch.dict('os.environ', {'N8N_API_KEY': 'test_key'}):
                    workflows = fetch_workflows()
                    self.assertEqual(len(workflows), 1)
                    self.assertEqual(workflows[0]["id"], "wf1")
        except Exception as e:
            self.fail(f"fetch_workflows test failed: {e}")


class TestBRWToMapping(unittest.TestCase):
    """Test Business Requirements Workbook to mapping converter."""

    def test_expected_tabs_defined(self):
        """Check BRW expected tabs are defined."""
        try:
            from brw_to_mapping import BRW_EXPECTED_TABS
            self.assertIsInstance(BRW_EXPECTED_TABS, list)
            self.assertGreater(len(BRW_EXPECTED_TABS), 0)
            self.assertIn("Cover", BRW_EXPECTED_TABS)
            self.assertIn("PBO List", BRW_EXPECTED_TABS)
        except ImportError:
            self.fail("brw_to_mapping import failed")

    def test_mapping_columns_defined(self):
        """Check mapping sheet columns are defined."""
        try:
            from brw_to_mapping import MAPPING_COLUMNS
            self.assertIsInstance(MAPPING_COLUMNS, list)
            self.assertGreater(len(MAPPING_COLUMNS), 5)
            self.assertIn("PBO ID", MAPPING_COLUMNS)
            self.assertIn("TUC ID", MAPPING_COLUMNS)
        except ImportError:
            self.fail("brw_to_mapping import failed")

    def test_has_xlsx_support(self):
        """Check if xlsx support is available."""
        try:
            from brw_to_mapping import HAS_XLSX
            self.assertIsInstance(HAS_XLSX, bool)
            # Just check it doesn't error; may be True or False depending on openpyxl
        except ImportError:
            self.fail("brw_to_mapping import failed")


class TestImportsClean(unittest.TestCase):
    """Verify all new modules import cleanly."""

    def test_all_modules_import(self):
        """Test all 5 drafter modules import without error."""
        modules = [
            'wdd_drafter',
            'qbr_drafter',
            'educate_drafter',
            'golive_auditor',
            'brw_to_mapping',
        ]
        for module in modules:
            with self.subTest(module=module):
                try:
                    __import__(module)
                except ImportError as e:
                    # Some modules have optional deps; check minimal imports
                    self.assertNotIn("No module", str(e), f"{module} missing core deps")
                except Exception as e:
                    self.fail(f"{module} failed: {e}")


if __name__ == '__main__':
    unittest.main(verbosity=2)
