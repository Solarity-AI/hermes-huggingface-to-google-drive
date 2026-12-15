#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""Regression tests for scripts/build-models.py and .github/workflows/refresh-models.yml."""
import importlib.util
import json
import pathlib
import re
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "refresh-models.yml"
BUILD_SCRIPT_PATH = ROOT / "scripts" / "build-models.py"


def load_build_models():
    spec = importlib.util.spec_from_file_location("build_models", BUILD_SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestRefreshModelsWorkflow(unittest.TestCase):
    def setUp(self):
        self.workflow = WORKFLOW_PATH.read_text(encoding="utf-8")

    def test_workflow_uses_run_unique_branch_and_pr_url(self):
        self.assertRegex(
            self.workflow,
            r'branch="chore/model-data-\$day-\$GITHUB_RUN_ID"',
            "refresh branch must include GITHUB_RUN_ID so same-day reruns cannot collide",
        )
        self.assertIn(
            'pr_url=$(gh pr create',
            self.workflow,
            "workflow must capture the created PR URL and merge that PR",
        )
        self.assertIn(
            'gh pr merge "$pr_url" --squash --delete-branch',
            self.workflow,
            "workflow must merge by the created PR URL",
        )

    def test_workflow_pins_checkout_action_to_sha(self):
        self.assertNotIn("actions/checkout@v4", self.workflow)
        self.assertRegex(
            self.workflow,
            r"uses:\s+actions/checkout@[0-9a-f]{40}\b",
            "actions/checkout must be pinned to a 40-character commit SHA",
        )

    def test_workflow_validates_both_json_and_js_via_script(self):
        self.assertIn(
            "python3 scripts/build-models.py --check",
            self.workflow,
            "workflow must validate both docs/models.json and docs/models.js via --check",
        )

    def test_workflow_records_run_url_and_step_summary(self):
        self.assertIn("GITHUB_STEP_SUMMARY", self.workflow)
        self.assertIn("actions/runs/", self.workflow)


class TestBuildModelsValidation(unittest.TestCase):
    def _write_fixture(self, root, queue, doc, js_text=None):
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "queue.json").write_text(json.dumps(queue, indent=2) + "\n", encoding="utf-8")
        (root / "docs" / "models.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        if js_text is None:
            js_text = "window.HERMES_MODELS = " + json.dumps(doc, indent=1) + ";\n"
        (root / "docs" / "models.js").write_text(js_text, encoding="utf-8")

    def test_build_models_uses_utc_date(self):
        mod = load_build_models()
        self.assertTrue(hasattr(mod, "utc_today"), "build-models.py must define utc_today()")
        self.assertRegex(mod.utc_today(), r"^\d{4}-\d{2}-\d{2}$")
        src = BUILD_SCRIPT_PATH.read_text(encoding="utf-8")
        self.assertIn("time.gmtime()", src)

    def test_validate_outputs_accepts_valid_and_rejects_defects(self):
        mod = load_build_models()
        self.assertTrue(hasattr(mod, "validate_outputs"), "build-models.py must define validate_outputs()")

        queue = [
            {"repo": "org/model-a", "gb": 100.0, "group": "frontier"},
            {"repo": "org/model-b", "gb": 200.5, "group": "uncensored"},
        ]
        good_doc = {
            "updated": "2026-12-15",
            "drive_gb_per_day": 730,
            "models": [
                {"repo": "org/model-a", "group": "frontier", "gb": 100.0},
                {"repo": "org/model-b", "group": "uncensored", "gb": 200.5},
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._write_fixture(root, queue, good_doc)
            self.assertEqual(mod.validate_outputs(root), [])

            # Defect 1: docs/models.js drifts from docs/models.json while models.json stays valid.
            stale_doc = dict(good_doc, updated="2026-12-10")
            self._write_fixture(
                root,
                queue,
                good_doc,
                js_text="window.HERMES_MODELS = " + json.dumps(stale_doc, indent=1) + ";\n",
            )
            problems = mod.validate_outputs(root)
            self.assertTrue(any("models.js" in p for p in problems), f"expected models.js mismatch error, got {problems}")

            # Defect 2: wrong repo list with the same length as queue.json.
            wrong_repo_doc = dict(
                good_doc,
                models=[
                    {"repo": "org/model-a", "group": "frontier", "gb": 100.0},
                    {"repo": "org/model-a", "group": "frontier", "gb": 100.0},
                ],
            )
            self._write_fixture(root, queue, wrong_repo_doc)
            problems = mod.validate_outputs(root)
            self.assertTrue(any("queue.json" in p for p in problems), f"expected repo parity error, got {problems}")

            # Defect 3: zero size.
            zero_gb_doc = dict(
                good_doc,
                models=[
                    {"repo": "org/model-a", "group": "frontier", "gb": 0},
                    {"repo": "org/model-b", "group": "uncensored", "gb": 200.5},
                ],
            )
            self._write_fixture(root, queue, zero_gb_doc)
            problems = mod.validate_outputs(root)
            self.assertTrue(any("size" in p for p in problems), f"expected size error, got {problems}")

            # Defect 4: invalid updated date.
            bad_date_doc = dict(good_doc, updated="12/15/2026")
            self._write_fixture(root, queue, bad_date_doc)
            problems = mod.validate_outputs(root)
            self.assertTrue(any("updated" in p for p in problems), f"expected updated date error, got {problems}")

    def test_repo_model_files_are_valid(self):
        mod = load_build_models()
        self.assertEqual(mod.validate_outputs(ROOT), [])


if __name__ == "__main__":
    unittest.main()
