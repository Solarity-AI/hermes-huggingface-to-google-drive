# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""Offline checks for the difference between planned and measured sizes."""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

import mirror


class ArchiveStatusTests(unittest.TestCase):
    def setUp(self):
        self.repo = "example/repo"
        self.queue = [{"repo": self.repo, "gb": 0.1}]
        self.files = [{"path": "file", "size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}]
        self.items = [
            {"Path": "_source.json", "Size": 400},
            {"Path": "file", "Size": 3, "Hashes": {"sha256": self.files[0]["sha256"]}},
        ]
        self.model = {"sha": "rev", "status": "verified", "bytes_done": 403}
        self.state = {"models": {self.repo: self.model}, "ledger": []}
        self.dest = "fake:archive/example__repo"

    def listing(self, items, code=0):
        return mock.Mock(returncode=code, stdout=json.dumps(items))

    def status(self):
        with mock.patch.object(mirror.subprocess, "run") as write:
            mirror.write_status(self.queue, self.state, "test")
        return write.call_args.kwargs["input"]

    def test_status_excludes_generated_manifest_and_never_uses_queue_as_target(self):
        with mock.patch.object(mirror, "rclone", return_value=self.listing(self.items)):
            mirror.refresh_report(self.model, self.dest, self.files)
        report = self.status()
        self.assertIn("| 0.1 | 3 | 3 | matched (1 SHA-256)", report)
        self.assertNotIn(" of ", report)
        self.assertNotIn("| 403 |", report)
        self.assertIn("| unknown |", report)  # No historical transfer time.

    def test_same_bytes_different_paths_and_duplicate_paths_cannot_pass(self):
        for listing in [[{"Path": "other", "Size": 3}], self.items + [self.items[1]]]:
            with self.subTest(listing=listing), mock.patch.object(mirror, "rclone", return_value=self.listing(listing)):
                self.assertNotIn("matched", mirror.payload_report(self.dest, self.files)["result"])

    def test_legacy_state_distinguishes_unavailable_from_zero(self):
        self.assertIn("| unknown | unknown | unchecked |", self.status())
        with mock.patch.object(mirror, "rclone", return_value=self.listing([], 1)):
            mirror.refresh_report(self.model, self.dest, self.files)
        self.assertIn("| 3 | unknown | unavailable |", self.status())

    def test_latest_successful_hash_time_survives_refresh_and_mismatch(self):
        with mock.patch.object(mirror, "rclone", return_value=self.listing(self.items)):
            mirror.refresh_report(self.model, self.dest, self.files)
        old = self.model["report"]["checked_at"]
        self.items[1]["Hashes"] = {"sha256": "0" * 64}
        with mock.patch.object(mirror, "rclone", return_value=self.listing(self.items)):
            mirror.refresh_report(self.model, self.dest, self.files)
        self.assertEqual(self.model["report"]["checked_at"], old)
        self.assertIn("| check checksum |", self.status())
        self.model["sha"] = "new-rev"
        self.assertIn("| unchecked |", self.status())

    def test_no_source_hash_or_no_drive_hash_never_invents_a_check(self):
        self.items[1].pop("Hashes")
        with mock.patch.object(mirror, "rclone", return_value=self.listing(self.items)):
            report = mirror.payload_report(self.dest, self.files)
            self.assertEqual(report["result"], "checksum unavailable")
            self.assertNotIn("checked_at", report)
            self.files[0]["sha256"] = None
            report = mirror.payload_report(self.dest, self.files)
            self.assertEqual(report["result"], "sizes only")
            self.assertNotIn("checked_at", report)

    def test_existing_verified_state_uses_metadata_once_without_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = pathlib.Path(tmp) / "state.json"
            queue_path = pathlib.Path(tmp) / "queue.json"
            queue_path.write_text(json.dumps(self.queue))
            state_path.write_text(json.dumps(self.state))
            def pinned(entry, state):
                return state["models"][entry["repo"]], self.files, None
            with (
                mock.patch.object(mirror, "STATE", state_path),
                mock.patch.object(mirror, "QUEUE", queue_path),
                mock.patch.object(mirror, "LOGS", pathlib.Path(tmp)),
                mock.patch.object(mirror, "manifest", side_effect=pinned),
                mock.patch.object(mirror, "copy_repo") as copy,
                mock.patch.object(mirror, "rclone", return_value=self.listing(self.items)) as read,
                mock.patch.object(mirror, "write_status") as write,
                mock.patch.object(sys, "argv", ["mirror.py", "--dry-run"]),
            ):
                self.assertEqual(mirror.main(), 0)
                read.assert_not_called()
                write.assert_not_called()
                sys.argv = ["mirror.py"]
                self.assertEqual(mirror.main(), 0)
                self.assertEqual(mirror.main(), 0)
                copy.assert_not_called()
                read.assert_called_once()
                self.assertEqual(read.call_args.args[0][0], "lsjson")
                self.assertNotIn("--download", read.call_args.args[0])
                stored = json.loads(state_path.read_text())["models"][self.repo]
                self.assertEqual(stored["status"], "verified")
                self.assertEqual(stored["report"]["actual"], 3)
                self.assertNotIn("transferred_at", stored)


if __name__ == "__main__":
    unittest.main()
