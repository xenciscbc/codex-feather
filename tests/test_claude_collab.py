"""Exercise the binding helper on disk without creating or changing Git worktrees."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/claude-collab/scripts"))
import collab  # noqa: E402

sys.path.pop(0)
CLAUDE = "agent/claude-A"
OTHER = "agent/claude-B"
CLIENT = "claude-cli"


class BindingTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory())
        self.main = Path(scratch).resolve() / "main 工作"
        self.linked = self.main.parent / "linked checkout"
        self.folder = self.main / ".feather/claude-collab"
        self.ignore = self.folder / ".gitignore"
        self.path = self.folder / "thread-A.json"
        self.current = self.linked
        self.enterContext(mock.patch.dict(os.environ, CODEX_THREAD_ID="thread-A"))
        self.enterContext(mock.patch.object(collab, "worktrees", side_effect=lambda: (self.current, self.main)))
        self.main.mkdir()
        self.linked.mkdir()

    def test_manual_start_bind_check_and_stop(self):
        self.assertEqual(collab.run("start")["status"], "waiting")
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {
            "codex_session_id": "thread-A", "claude_session_id": None, "worktree": str(self.linked)
        })
        with self.assertRaises(ValueError):
            collab.run("check", CLAUDE, CLIENT)
        self.assertEqual(collab.run("bind", CLAUDE, CLIENT)["status"], "bound")
        before = self.path.read_bytes()
        self.assertEqual(collab.run("check", CLAUDE, CLIENT)["status"], "matched")
        for action in ("bind", "check"):
            with self.assertRaises(collab.OtherSender):
                collab.run(action, OTHER, CLIENT)
        self.assertEqual(collab.run("check", CLAUDE, CLIENT)["status"], "matched")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(collab.run("stop")["status"], "stopped")
        self.assertEqual(list(self.folder.iterdir()), [self.ignore])
        self.assertEqual(self.ignore.read_bytes(), b"*\n")
        self.assertFalse((self.linked / ".feather").exists())

    def test_git_ignores_state_lock_and_ignore_file_without_root_changes(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.main, env=env, timeout=15)

        git("init", "--quiet")
        root_ignore = self.main / ".gitignore"
        root_ignore.write_bytes(b"*.log\n")
        before = git("status", "--porcelain", "-uall")
        collab.run("start")
        self.assertEqual(self.ignore.read_bytes(), b"*\n")
        names = [f".feather/claude-collab/{name}" for name in
                 (".gitignore", "thread-A.json", "thread-A.lock", "thread-A.tmp")]
        ignored = git("check-ignore", "--", *names)
        self.assertEqual(ignored.decode().splitlines(), names)
        self.assertEqual(git("status", "--porcelain", "-uall"), before)
        self.assertEqual(root_ignore.read_bytes(), b"*.log\n")

    def test_existing_custom_rules_survive_restart_and_stop(self):
        self.folder.mkdir(parents=True)
        custom = b"# local rules\r\n*\r\n!keep.txt\r\n"
        self.ignore.write_bytes(custom)
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        collab.run("start")
        collab.run("stop")
        self.assertEqual(self.ignore.read_bytes(), custom)
        self.assertFalse((self.main / ".gitignore").exists())

    def test_unsafe_ignore_path_refuses_start_before_creating_state_or_lock(self):
        self.folder.mkdir(parents=True)
        other = self.main / "untouched"
        other.write_bytes(b"keep")
        os.link(other, self.ignore)
        with self.assertRaises(ValueError):
            collab.run("start")
        self.assertEqual(other.read_bytes(), b"keep")
        self.assertEqual(list(self.folder.iterdir()), [self.ignore])

    def test_thread_isolation_and_explicit_restart(self):
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        with mock.patch.dict(os.environ, CODEX_THREAD_ID="thread-B"):
            collab.run("start")
            collab.run("bind", OTHER, CLIENT)
        collab.run("start")
        self.assertIsNone(json.loads(self.path.read_bytes())["claude_session_id"])
        collab.run("bind", OTHER, CLIENT)
        collab.run("stop")
        with mock.patch.dict(os.environ, CODEX_THREAD_ID="thread-B"):
            self.assertEqual(collab.run("check", OTHER, CLIENT)["status"], "matched")

    def test_changed_checkout_cannot_use_binding(self):
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        self.current = self.main
        with self.assertRaises(ValueError):
            collab.run("check", CLAUDE, CLIENT)
        self.assertTrue(self.path.exists())

    def test_missing_or_corrupt_state_never_recreated_by_sender(self):
        for action in ("bind", "check"):
            with self.assertRaises(FileNotFoundError):
                collab.run(action, CLAUDE, CLIENT)
        self.assertFalse(self.folder.exists())
        collab.run("start")
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            collab.run("bind", CLAUDE, CLIENT)
        self.assertFalse(self.path.exists())
        for payload in (b"{", b"{}", b"null", b'{"claude_session_id":null}'):
            self.path.write_bytes(payload)
            for action in ("bind", "check"):
                with self.assertRaises(ValueError):
                    collab.run(action, CLAUDE, CLIENT)
            self.assertEqual(self.path.read_bytes(), payload)

    def test_invalid_identities_fail_before_binding(self):
        for thread in ("", "../other", "bad/name", "x:y"):
            with mock.patch.dict(os.environ, CODEX_THREAD_ID=thread), self.assertRaises(ValueError):
                collab.run("start")
        collab.run("start")
        for sender, client in ((CLAUDE, "codex-desktop"), ("", CLIENT), ("id", CLIENT)):
            with self.assertRaises(ValueError):
                collab.run("bind", sender, client)
        self.assertIsNone(json.loads(self.path.read_bytes())["claude_session_id"])

    def test_invalid_stored_sender_is_a_state_error(self):
        collab.run("start")
        state = json.loads(self.path.read_bytes())
        state["claude_session_id"] = "incomplete"
        self.path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Malformed Claude"):
            collab.run("check", CLAUDE, CLIENT)

    def test_denied_write_preserves_old_state_and_never_falls_back(self):
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        with mock.patch.object(os, "replace", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                collab.run("start")
        self.assertEqual(collab.run("check", CLAUDE, CLIENT)["status"], "matched")
        self.assertCountEqual(self.folder.iterdir(), [self.path, self.ignore])
        self.assertFalse((self.linked / ".feather").exists())

    def test_competing_writer_cannot_reset_or_remove_lock(self):
        collab.run("start")
        guard = self.path.with_suffix(".lock")
        guard.touch()
        for action in ("start", "stop"):
            with self.assertRaises(FileExistsError):
                collab.run(action)
        self.assertTrue(guard.exists())
        self.assertTrue(self.path.exists())

    def test_shared_state_file_cannot_overwrite_another_thread(self):
        collab.run("start")
        sibling = self.folder / "thread-B.json"
        os.link(self.path, sibling)
        with self.assertRaises(ValueError):
            collab.run("bind", CLAUDE, CLIENT)
        self.assertIsNone(json.loads(sibling.read_bytes())["claude_session_id"])


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.main = tmp / "main repo"
        self.work = tmp / "功能 checkout"
        (self.main / ".git").mkdir(parents=True)
        (self.work / "subdir").mkdir(parents=True)
        self.enterContext(mock.patch.object(Path, "cwd", return_value=self.work / "subdir"))
        self.output = f"worktree {self.main}\0HEAD abc\0\0worktree {self.work}\0detached\0\0"

    def resolve(self, listing):
        with mock.patch.object(subprocess, "run", side_effect=[
            subprocess.CompletedProcess([], 0, f"{self.work}\n".encode()),
            subprocess.CompletedProcess([], 0, listing.encode()),
        ]) as git:
            result = collab.worktrees()
            self.assertEqual([call.args[0] for call in git.call_args_list], [
                ["git", "rev-parse", "--show-toplevel"],
                ["git", "worktree", "list", "--porcelain", "-z"],
            ])
            return result

    def test_resolve_linked_checkout_from_subdirectory(self):
        self.assertEqual(self.resolve(self.output), (self.work, self.main))

    def test_refuse_bare_truncated_or_unregistered_worktree(self):
        for output in ("", self.output[:-1], self.output.replace("HEAD abc", "bare"),
                       f"worktree {self.main}\0\0", "worktree relative\0\0"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                self.resolve(output)


if __name__ == "__main__":
    unittest.main()
