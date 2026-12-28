import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from baseevidence.audit import STAGES
from baseevidence.cli import main
from baseevidence.outcomes import DESIGNS, DOMAINS, HIERARCHIES, SIGNAL_ROLES, STATUSES


class SchemaExportChecks(unittest.TestCase):
    def test_schema_export_matches_module_vocabularies(self):
        """The export lists controlled vocabularies for external pre-validation.

        An exported vocabulary is a declaration of accepted values, not
        validation of any submitted document and not an interpretation of it.
        """
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(main(["schema"]), 0)
        exported = json.loads(buffer.getvalue())
        self.assertEqual(exported["schema_version"], 1)
        self.assertEqual(exported["status"], "vocabulary_export_not_validation")
        self.assertEqual(exported["study_stages"], sorted(STAGES))
        self.assertEqual(exported["outcome_domains"], sorted(DOMAINS))
        self.assertEqual(exported["signal_roles"], sorted(SIGNAL_ROLES))
        self.assertEqual(exported["observation_statuses"], sorted(STATUSES))
        self.assertEqual(exported["comparison_designs"], sorted(DESIGNS))
        self.assertEqual(exported["endpoint_hierarchies"], sorted(HIERARCHIES))

    def test_schema_list_contracts_and_contract_export(self):
        listed_buf = io.StringIO()
        with redirect_stdout(listed_buf):
            self.assertEqual(main(["schema", "--list-contracts"]), 0)
        listed = json.loads(listed_buf.getvalue())
        self.assertEqual(listed["status"], "contract_registry_listing")
        self.assertEqual(listed["count"], 20)
        scope_keys = [item["scope_key"] for item in listed["contracts"]]
        self.assertEqual(len(set(scope_keys)), 20)
        for scope_key in scope_keys:
            with self.subTest(scope_key=scope_key):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(main(["schema", "--contract", scope_key]), 0)
                doc = json.loads(buf.getvalue())
                self.assertEqual(doc["scope_key"], scope_key)
                for req_key in (
                    "schema_id",
                    "input_schema_id",
                    "required_root_keys",
                    "enums",
                    "nonclaims",
                    "ledger_domains",
                    "ledger_selectors",
                    "limits",
                ):
                    self.assertIn(req_key, doc)

        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["schema", "--contract", "nonexistent_contract_xyz"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("Unknown contract scope_key", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()