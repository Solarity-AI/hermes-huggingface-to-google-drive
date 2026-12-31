# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""Offline resume and checksum regression tests for mirror.py using fake storage."""

import hashlib
import json
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mirror  # noqa: E402


class FakeStorage:
    """In-memory rclone destination with scripted failure and corruption hooks."""

    def __init__(self, source_blobs, fail_once_paths=None, corrupt_paths=None):
        self.source_blobs = dict(source_blobs)
        self.fail_once_paths = set(fail_once_paths or ())
        self.corrupt_paths = dict(corrupt_paths or {})
        self.dest_files = {}  # dest_prefix -> {rel_path: bytes}
        self.copy_calls = []  # list of rel_paths attempted by copyurl
        self.deleted = []
        self.status_notes = []

    def _split_target(self, target):
        for prefix in list(self.dest_files.keys()) + [mirror.ROOT]:
            if target.startswith(prefix + "/"):
                rest = target[len(prefix) + 1 :]
                if prefix == mirror.ROOT and "/" in rest:
                    slug, rel = rest.split("/", 1)
                    return f"{mirror.ROOT}/{slug}", rel
                return prefix, rest
        return target, ""

    def run_rclone(self, args, check=False, capture=True):
        cmd = args[0]
        if cmd == "size":
            dest = args[-1]
            total = sum(len(b) for b in self.dest_files.get(dest, {}).values())
            return types.SimpleNamespace(
                returncode=0, stdout=json.dumps({"bytes": total}), stderr=""
            )
        if cmd == "lsjson":
            dest = args[-1]
            items = [
                {"Path": p, "Size": len(b)}
                for p, b in sorted(self.dest_files.get(dest, {}).items())
            ]
            return types.SimpleNamespace(
                returncode=0, stdout=json.dumps(items), stderr=""
            )
        if cmd == "copyurl":
            target = args[2]
            dest, rel = self._split_target(target)
            self.copy_calls.append(rel)
            if rel in self.fail_once_paths:
                self.fail_once_paths.remove(rel)
                return types.SimpleNamespace(
                    returncode=1, stdout="", stderr="simulated transfer drop"
                )
            payload = self.corrupt_paths.get(rel, self.source_blobs[rel])
            self.dest_files.setdefault(dest, {})[rel] = payload
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        if cmd == "hashsum":
            dest = args[-1]
            lines = []
            for rel, data in sorted(self.dest_files.get(dest, {}).items()):
                digest = hashlib.sha256(data).hexdigest()
                lines.append(f"{digest}  {rel}")
            return types.SimpleNamespace(
                returncode=0, stdout="\n".join(lines) + "\n", stderr=""
            )
        if cmd == "deletefile":
            target = args[1]
            dest, rel = self._split_target(target)
            self.deleted.append(rel)
            self.dest_files.get(dest, {}).pop(rel, None)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")

    def run_subprocess(self, argv, **kwargs):
        if argv[:2] == ["rclone", "rcat"]:
            if argv[2].endswith("/STATUS.md"):
                self.status_notes.append(kwargs.get("input", ""))
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")


class ResumeTransferTests(unittest.TestCase):
    def _build_env(self, tmp_path, blobs):
        home = tmp_path / "mirror"
        home.mkdir()
        repo = "example/test-model-3parts"
        (home / "queue.json").write_text(
            json.dumps([{"repo": repo, "group": "test", "gb": 1}]),
            encoding="utf-8",
        )
        siblings = [
            {
                "rfilename": name,
                "size": len(data),
                "lfs": {"sha256": hashlib.sha256(data).hexdigest()},
            }
            for name, data in blobs.items()
        ]
        manifest_payload = {
            "sha": "0123456789abcdef0123456789abcdef01234567",
            "siblings": siblings,
            "cardData": {"license": "mit"},
        }
        return home, repo, manifest_payload

    def _run_mirror(self, home, storage, manifest_payload, argv):
        with (
            mock.patch.object(mirror, "HOME", home),
            mock.patch.object(mirror, "QUEUE", home / "queue.json"),
            mock.patch.object(mirror, "STATE", home / "state.json"),
            mock.patch.object(mirror, "LISTS", home / "lists"),
            mock.patch.object(mirror, "LOGS", home / "logs"),
            mock.patch.object(mirror, "ROOT", "fake:archive"),
            mock.patch.object(mirror, "http_json", return_value=manifest_payload),
            mock.patch.object(mirror, "rclone", side_effect=storage.run_rclone),
            mock.patch.object(mirror.subprocess, "run", side_effect=storage.run_subprocess),
            mock.patch.object(sys, "argv", ["mirror.py"] + argv),
        ):
            return mirror.main()

    def test_interrupted_3_part_transfer_resumes_without_repeating_verified_parts(self):
        blobs = {
            "part-1.gguf": b"A" * 4096,
            "part-2.gguf": b"B" * 4096,
            "part-3.gguf": b"C" * 4096,
        }
        with tempfile.TemporaryDirectory() as td:
            home, repo, manifest_payload = self._build_env(pathlib.Path(td), blobs)
            storage = FakeStorage(blobs, fail_once_paths={"part-2.gguf"})

            rc1 = self._run_mirror(
                home, storage, manifest_payload, ["--method", "copyurl"]
            )
            self.assertEqual(rc1, 1)
            self.assertEqual(storage.copy_calls, ["part-1.gguf", "part-2.gguf"])
            state1 = json.loads((home / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state1["models"][repo]["status"], "in_progress")
            first = state1["models"][repo]
            self.assertEqual(first["report"]["actual"], 4096)
            self.assertEqual(first["report"]["expected"], 12288)
            self.assertGreater(first["transferred_at"], 0)
            self.assertNotIn("checked_at", first["report"])

            rc2 = self._run_mirror(
                home, storage, manifest_payload, ["--method", "copyurl"]
            )
            self.assertEqual(rc2, 0)
            # part-1.gguf must NOT be copied a second time after resume.
            self.assertEqual(
                storage.copy_calls,
                ["part-1.gguf", "part-2.gguf", "part-2.gguf", "part-3.gguf"],
            )
            self.assertEqual(len(storage.dest_files), 1)
            dest_map = next(iter(storage.dest_files.values()))
            self.assertEqual(dest_map, blobs)
            state2 = json.loads((home / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state2["models"][repo]["status"], "verified")
            last = state2["models"][repo]
            self.assertEqual(last["report"]["actual"], 12288)
            self.assertGreaterEqual(last["report"]["checked_at"], last["transferred_at"])

    def test_mismatched_digest_hard_fails_and_deletes_corrupt_file(self):
        blobs = {
            "part-1.gguf": b"A" * 4096,
            "part-2.gguf": b"B" * 4096,
            "part-3.gguf": b"C" * 4096,
        }
        with tempfile.TemporaryDirectory() as td:
            home, repo, manifest_payload = self._build_env(pathlib.Path(td), blobs)
            storage = FakeStorage(
                blobs, corrupt_paths={"part-2.gguf": b"X" * 4096}
            )

            rc = self._run_mirror(
                home, storage, manifest_payload, ["--method", "copyurl"]
            )
            self.assertEqual(rc, 2)
            self.assertEqual(storage.deleted, ["part-2.gguf"])
            dest_map = next(iter(storage.dest_files.values()))
            self.assertNotIn("part-2.gguf", dest_map)
            state = json.loads((home / "state.json").read_text(encoding="utf-8"))
            self.assertNotEqual(state["models"][repo]["status"], "verified")


if __name__ == "__main__":
    unittest.main()
