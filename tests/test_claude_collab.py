"""Exercise the binding helper on disk, including disposable linked worktrees."""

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
        self.enterContext(mock.patch.object(
            collab, "worktrees", side_effect=lambda: (self.current, self.main, [self.main, self.linked])
        ))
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

    def test_running_helper_outside_launch_checkout_is_still_an_error(self):
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        self.current = self.main
        with self.assertRaises(ValueError):
            collab.run("check", CLAUDE, CLIENT)
        self.assertTrue(self.path.exists())

    def test_target_cannot_be_used_to_switch_sender_or_reset_the_session(self):
        collab.run("start")
        collab.run("bind", CLAUDE, CLIENT)
        before = self.path.read_bytes()
        with self.assertRaises(collab.OtherSender):
            collab.run("check", OTHER, CLIENT, worktree="invalid")
        for action in ("start", "stop"):
            with self.assertRaises(ValueError):
                collab.run(action, worktree=str(self.main))
        self.assertEqual(self.path.read_bytes(), before)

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
        self.assertEqual(self.resolve(self.output), (self.work, self.main, [self.main, self.work]))

    def test_prunable_checkout_is_not_a_target(self):
        listing = self.output + f"worktree {self.main / 'stale'}\0prunable missing gitdir\0\0"
        self.assertEqual(self.resolve(listing)[2], [self.main, self.work])

    def test_refuse_bare_truncated_or_unregistered_worktree(self):
        for output in ("", self.output[:-1], self.output.replace("HEAD abc", "bare"),
                       f"worktree {self.main}\0\0", "worktree relative\0\0"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                self.resolve(output)


class AssignmentTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.main = tmp / "main"
        self.linked = self.main / ".claude" / "worktrees" / "派工 A"
        self.other = tmp / "other"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, CODEX_THREAD_ID="F01")
        self.main.mkdir()
        self.git("init", "--quiet")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "--quiet", "--allow-empty", "-m", "fixture")
        self.git("worktree", "add", "--quiet", "--detach", str(self.linked), "HEAD")
        self.launch = self.main
        self.state = self.main / ".feather/claude-collab/F01.json"

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.main, env=self.env, check=True, timeout=30)

    def invoke(self, action, target=None, *, expected):
        args = [sys.executable, "-I", "-B", str(Path(collab.__file__).resolve()), action]
        if action in ("bind", "check"):
            args.extend(["--client", CLIENT, "--sender", CLAUDE])
        if target is not None:
            args.extend(["--worktree", str(target)])
        result = subprocess.run(args, cwd=self.launch, env=self.env, capture_output=True, timeout=40)
        self.assertEqual(result.returncode, int(expected == "blocked"), result.stderr + result.stdout)
        response = json.loads(result.stdout)
        self.assertEqual(response["status"], expected, response)
        return response

    def test_f01_main_to_nested_linked_and_back_without_rebinding(self):
        self.invoke("start", expected="waiting")
        bound = self.invoke("bind", self.linked, expected="bound")
        self.assertEqual(Path(bound["target_worktree"]), self.linked)
        probe = Path(bound["target_worktree"]) / "write-probe.txt"
        probe.write_text("F01", encoding="utf-8")
        self.assertEqual((self.linked / probe.name).read_text(encoding="utf-8"), "F01")
        self.assertFalse((self.main / probe.name).exists())
        original = self.state.read_bytes()
        self.assertEqual(json.loads(original), {
            "codex_session_id": "F01", "claude_session_id": CLAUDE, "worktree": str(self.main)
        })
        for requested, target in ((None, self.main), (self.linked, self.linked), (self.main, self.main)):
            response = self.invoke("check", requested, expected="matched")
            self.assertEqual(Path(response["target_worktree"]), target)
            self.assertEqual(original, self.state.read_bytes())
        self.invoke("stop", expected="stopped")
        self.assertFalse(self.state.exists())

    def test_invalid_target_blocks_only_that_assignment_and_never_falls_back(self):
        self.git("init", "--quiet", str(self.other))
        self.invoke("start", expected="waiting")
        blocked = self.invoke("bind", self.other, expected="blocked")
        self.assertEqual(blocked["claude_session_id"], CLAUDE)
        self.assertNotIn("target_worktree", blocked)
        before = self.state.read_bytes()
        for target in ("", ".", self.linked.relative_to(self.main), self.linked.parent, self.other):
            with self.subTest(target=target):
                self.assertNotIn("target_worktree", self.invoke("check", target, expected="blocked"))
        self.invoke("check", self.linked, expected="matched")
        self.assertFalse((self.other / ".feather").exists())
        self.assertEqual(self.state.read_bytes(), before)

    def test_registered_path_reused_by_another_repository_is_blocked(self):
        self.invoke("start", expected="waiting")
        self.invoke("bind", expected="bound")
        self.linked.rename(self.main.parent / "moved")
        self.git("init", "--quiet", str(self.linked))
        self.invoke("check", self.linked, expected="blocked")
        self.invoke("check", expected="matched")

    def test_linked_launch_defaults_to_itself_and_allows_new_sibling(self):
        self.launch = self.linked
        self.invoke("start", expected="waiting")
        bound = self.invoke("bind", self.main, expected="bound")
        self.assertEqual(Path(bound["target_worktree"]), self.main)
        sibling = self.other
        self.git("worktree", "add", "--quiet", "--detach", str(sibling), "HEAD")
        reply = self.invoke("check", sibling, expected="matched")
        self.assertEqual(Path(reply["target_worktree"]), sibling)
        self.git("worktree", "remove", str(sibling))
        self.invoke("check", sibling, expected="blocked")
        reply = self.invoke("check", expected="matched")
        self.assertEqual(Path(reply["target_worktree"]), self.launch)
        self.assertFalse((self.linked / ".feather").exists())


if __name__ == "__main__":
    unittest.main()
