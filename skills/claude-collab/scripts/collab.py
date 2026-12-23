"""Manage one manually enabled Codex thread's Claude binding. Python 3.11+, stdlib only."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


class OtherSender(ValueError):
    """Ignore this request without interrupting the bound session."""


SENDER = re.compile(r"[\w.-]+/[\w.-]+")


def worktrees() -> tuple[Path, Path, list[Path]]:
    # The handoff and lease helpers perform other Git operations. Keep this list closed.
    def git(*args):
        result = subprocess.run(
            ["git", *args], capture_output=True, timeout=15, stdin=subprocess.DEVNULL
        )
        if result.returncode:
            raise ValueError(result.stderr.decode("utf-8", "replace").strip() or "Git lookup failed")
        return result.stdout.decode("utf-8")

    top = git("rev-parse", "--show-toplevel").removesuffix("\n").removesuffix("\r")
    listing = git("worktree", "list", "--porcelain", "-z")
    if not listing.endswith("\0\0") or not Path(top).is_absolute():
        raise ValueError("Incomplete worktree information")
    records = [row.split("\0") for row in listing[:-2].split("\0\0")]
    if any(not row[0].startswith("worktree ") for row in records):
        raise ValueError("Cannot identify a main working checkout")
    roots = []
    for index, row in enumerate(records):
        if any(field.partition(" ")[0] in {"prunable", "bare"} for field in row[1:]):
            if index == 0:
                raise ValueError("Main checkout is unavailable")
            continue
        roots.append(Path(row[0].removeprefix("worktree ")))
    current = Path(top).resolve(strict=True)
    if (not roots[0].is_absolute() or not Path.cwd().resolve().is_relative_to(current)
            or not any(root.is_absolute() and root.resolve() == current for root in roots)):
        raise ValueError("Current checkout does not match the worktree list")
    main = roots[0].resolve(strict=True)
    if not (main / ".git").exists():
        raise ValueError("Main checkout is unavailable")
    return current, main, roots


def git_directory(root: Path) -> Path:
    marker = root / ".git"
    if marker.is_dir():
        return marker.resolve(strict=True)
    if not marker.is_file():
        raise ValueError("Missing worktree metadata")
    pointer = marker.read_text(encoding="utf-8").rstrip("\r\n")
    if not pointer.startswith("gitdir: "):
        raise ValueError("Invalid worktree metadata")
    return (root / pointer.removeprefix("gitdir: ")).resolve(strict=True)


def assignment_target(requested: str | None, launch: Path, roots: list[Path]) -> Path:
    """Select a listed root for this request without changing cwd or the binding."""
    if requested is None:
        return launch
    target = Path(requested)
    if not target.is_absolute() or target not in roots:
        raise ValueError("Expected an absolute worktree root registered in the launch repository")
    resolved = target.resolve(strict=True)
    if resolved != target or not resolved.is_dir():
        raise ValueError("Assigned worktree is missing or redirected")
    # Git can still list an old path after another checkout has taken its place.
    # Verify both pointers without running Git inside the requested checkout.
    if target != roots[0]:
        admin = git_directory(target)
        if admin.parent != git_directory(roots[0]) / "worktrees":
            raise ValueError("Assigned worktree belongs to another repository")
        backlink = (admin / "gitdir").read_text(encoding="utf-8").rstrip("\r\n")
        if (admin / backlink).resolve(strict=True) != resolved / ".git":
            raise ValueError("Assigned worktree registration does not match its checkout")
    return resolved


def check_path(path: Path, *, directory: bool) -> None:
    info = path.lstat()
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Redirected state path: {path}")
    if directory:
        valid = stat.S_ISDIR(info.st_mode)
    else:
        valid = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not valid:
        raise ValueError(f"Unsafe state path: {path}")


def ensure_ignore_file(folder: Path) -> None:
    """Give all threads one local ignore file. Never replace a project's existing rules."""
    path = folder / ".gitignore"
    try:
        with path.open("xb") as stream:
            stream.write(b"*\n")
    except FileExistsError:
        check_path(path, directory=False)


def write_state(path: Path, state: dict) -> None:
    stream = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=path.stem + ".", delete=False
    )
    temp = Path(stream.name)
    try:
        with stream:
            json.dump(state, stream, ensure_ascii=False)
            stream.write("\n")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def run(action: str, sender: str | None = None, client: str | None = None,
        worktree: str | None = None) -> dict:
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", thread):
        raise ValueError("Missing or invalid CODEX_THREAD_ID")
    if os.name == "nt" and (os.path.isreserved(thread) if hasattr(os.path, "isreserved")
                            else Path(thread).is_reserved()):
        raise ValueError("Reserved thread filename")
    if action in ("bind", "check"):
        if client != "claude-cli" or not SENDER.fullmatch(sender or ""):
            raise OtherSender("Expected claude-cli and the full agent/session_id from the sender header")
    elif action not in ("start", "stop") or any(arg is not None for arg in (sender, client, worktree)):
        raise ValueError("Invalid session control command")

    current, main, roots = worktrees()
    folder = main
    for part in (".feather", "claude-collab"):
        folder = folder / part
        if action == "start":
            folder.mkdir(mode=0o700, exist_ok=True)
        check_path(folder, directory=True)
    if action == "start":
        ensure_ignore_file(folder)
    path = folder / (thread + ".json")
    identity = {"codex_session_id": thread, "worktree": str(current)}

    def assignment(status: str) -> dict:
        # A bad target blocks this request alone. Keep the verified sender bound.
        binding = {**identity, "claude_session_id": sender}
        try:
            target = assignment_target(worktree, current, roots)
        except (OSError, ValueError, RuntimeError) as error:
            return {"status": "blocked", **binding, "message": str(error)}
        return {"status": status, **binding, "target_worktree": str(target)}

    def read_binding():
        check_path(path, directory=False)
        state = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or state.keys() != identity.keys() | {"claude_session_id"}:
            raise ValueError("Malformed binding")
        if any(state[key] != value for key, value in identity.items()):
            raise ValueError("Binding belongs to a different Codex thread or worktree")
        bound = state["claude_session_id"]
        if bound is not None and (not isinstance(bound, str) or not SENDER.fullmatch(bound)):
            raise ValueError("Malformed Claude session ID in binding")
        return bound

    # Normal follow-ups never create or repair a binding, even if the file vanished.
    if action == "check":
        bound = read_binding()
        if bound is None:
            raise ValueError("No bound sender")
        if bound != sender:
            raise OtherSender("Sender does not match the bound Claude session")
        return assignment("matched")

    # Serialize competing first messages and manual resets for this thread only.
    guard = path.with_suffix(".lock")
    with guard.open("x"):
        pass
    try:
        if action == "start":
            try:
                check_path(path, directory=False)
            except FileNotFoundError:
                pass
            write_state(path, {**identity, "claude_session_id": None})
            return {"status": "waiting", **identity, "path": str(path)}
        bound = read_binding()
        if action == "stop":
            path.unlink()
            return {"status": "stopped", **identity}
        if bound is not None:
            if bound != sender:
                raise OtherSender("Already bound to another sender")
            raise ValueError("Already bound. Only the user can restart collaboration")
        write_state(path, {**identity, "claude_session_id": sender})
        return assignment("bound")
    finally:
        guard.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "bind", "check", "stop"))
    parser.add_argument("--sender")
    parser.add_argument("--client")
    parser.add_argument("--worktree", help="Absolute worktree root for this bind/check request only")
    try:
        result = run(**vars(parser.parse_args()))
    except OtherSender as error:
        print(json.dumps({"status": "rejected", "message": str(error)}))
        return 1
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "error", "message": str(error)}))
        return 1
    print(json.dumps(result))
    return 1 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
