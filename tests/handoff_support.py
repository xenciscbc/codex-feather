"""Synthetic handoff fixture link helpers, adapted from cc-feather."""
import os
import shutil
import stat
import unittest
from pathlib import Path

def make_directory_link(link: Path, target: Path) -> None:
    """Link a directory with a junction on Windows, else a symlink; skip when neither works."""
    if os.name == "nt":
        try:
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            return
        except (ImportError, OSError):
            pass
    try:
        os.symlink(target, link, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        raise unittest.SkipTest(f"directory link creation unavailable: {exc}")


def remove_directory_link(link: Path) -> None:
    """Remove the link itself, never its target's content."""
    try:
        os.unlink(link)
    except (IsADirectoryError, PermissionError):
        os.rmdir(link)


def remove_link_base(base: Path) -> None:
    # Unlink every directory link first so removing the tree never reaches through one.
    for current, directories, _ in os.walk(base):
        for name in list(directories):
            info = (Path(current) / name).lstat()
            if stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400):
                remove_directory_link(Path(current) / name)
                directories.remove(name)
    shutil.rmtree(base)
