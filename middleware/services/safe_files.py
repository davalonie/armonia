"""Linux filesystem operations anchored to open directory descriptors.

Never resolve symlinks, guess a file by tags, or fall back to another library.
Only a dedicated music tree may be configured. Other host paths must not be
mounted into the container. Untrusted processes must not own its parent mount.
"""
import asyncio
import hashlib
import os
import shutil
import stat
import uuid
from contextlib import contextmanager, nullcontext
from pathlib import Path

from config import MUSIC_DIR


async def run_blocking(fn, *args, **kwargs):
    """Keep enclosing reservations/staging alive until a disk worker finishes."""
    task = asyncio.create_task(asyncio.to_thread(fn, *args, **kwargs))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
        try:
            task.result()
        finally:
            raise asyncio.CancelledError() from None


def library_root(library_path: str | None, music_dir: str | None = None) -> Path:
    root = Path(music_dir or MUSIC_DIR)
    candidate = Path(library_path) if library_path else root
    if not root.is_absolute() or not candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("invalid library root")
    candidate.relative_to(root)  # lexical check only: traversal below uses NOFOLLOW
    return candidate


@contextmanager
def directory(path: Path, *, create: bool = False):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("absolute contained directory required")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def relative_file(root: Path, reported: str) -> Path:
    p = Path(reported)
    if ".." in p.parts or not reported or "\x00" in reported:
        raise ValueError("invalid music path")
    if p.is_absolute():
        p = p.relative_to(root)
    if not p.parts or p.name in {"", ".", ".."}:
        raise ValueError("invalid music path")
    return p


def unlink_music(root: Path, reported: str) -> Path:
    rel = relative_file(root, reported)
    with directory(root / rel.parent) as fd:
        st = os.stat(rel.name, dir_fd=fd, follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("not a regular music file")
        object_name = None
        object_root = Path(MUSIC_DIR)
        try:
            (root / rel).relative_to(object_root)
            if st.st_nlink > 1:
                digest = hashlib.sha256()
                audio_fd = os.open(rel.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
                with os.fdopen(audio_fd, "rb") as audio:
                    for chunk in iter(lambda: audio.read(1024 * 1024), b""):
                        digest.update(chunk)
                object_name = digest.hexdigest() + rel.suffix.lower()
        except ValueError:
            # Direct unit callers and legacy files may sit outside MUSIC_DIR.
            pass
        # unlink never follows the final component, including a concurrent swap.
        os.unlink(rel.name, dir_fd=fd)
    if object_name:
        try:
            with directory(object_root / ".requiem-objects") as object_fd:
                object_stat = os.stat(object_name, dir_fd=object_fd, follow_symlinks=False)
                if ((object_stat.st_dev, object_stat.st_ino) == (st.st_dev, st.st_ino)
                        and object_stat.st_nlink == 1):
                    os.unlink(object_name, dir_fd=object_fd)
        except FileNotFoundError:
            pass
    return root / rel


def private_file_exists(root: Path, reported: str) -> bool:
    """Check a recorded publication without following any symlink or opening it."""
    rel = relative_file(root, reported)
    try:
        with directory(root / rel.parent) as fd:
            st = os.stat(rel.name, dir_fd=fd, follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode):
                raise ValueError("not a regular music file")
            return True
    except FileNotFoundError:
        return False


def _link_into_library(object_fd: int, object_name: str, library_fd: int, name: str) -> None:
    os.link(object_name, name, src_dir_fd=object_fd, dst_dir_fd=library_fd, follow_symlinks=False)


def publish(staged: Path, root: Path, artist: str, stem: str, final_guard=nullcontext, record_intent=None,
            object_root: Path | None = None) -> str:
    """Store audio once, then atomically hard-link it into the owner's library.

    The content-addressed object directory and per-user libraries must share a
    filesystem. UUID destinations preserve older downloads and never overwrite.
    """
    if any(Path(s).name != s or s in {"", ".", ".."} for s in (artist, stem)):
        raise ValueError("invalid filename")
    with directory(root):
        pass  # roots must already exist; do not create arbitrary host trees
    shared_root = Path(object_root) if object_root is not None else root
    if not shared_root.is_absolute() or ".." in shared_root.parts:
        raise ValueError("invalid object-store root")
    root.relative_to(shared_root)
    with directory(shared_root):
        pass
    digest = hashlib.sha256()
    with staged.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(chunk)
    object_name = digest.hexdigest() + staged.suffix.lower()
    unique = uuid.uuid4().hex
    temp = f".object-{unique}"
    name = f"{stem[:160]} [{unique}]{staged.suffix.lower()}"
    # Persist the intended path before writing a durable object or final link.
    # Recovery can distinguish a completed link from an interrupted publication.
    if record_intent:
        record_intent(str(root / artist / name))
    with directory(shared_root / ".requiem-objects", create=True) as object_fd:
        object_stat = os.fstat(object_fd)
        with directory(root / artist, create=True) as library_fd:
            if object_stat.st_dev != os.fstat(library_fd).st_dev:
                raise OSError("personal music libraries and the Requiem object store must share a filesystem")
            out = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=object_fd)
            try:
                with os.fdopen(out, "wb") as dst, staged.open("rb") as src:
                    shutil.copyfileobj(src, dst)
                    dst.flush()
                    os.fsync(dst.fileno())
                actual = hashlib.sha256()
                read_fd = os.open(temp, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=object_fd)
                with os.fdopen(read_fd, "rb") as obj:
                    for chunk in iter(lambda: obj.read(1024 * 1024), b""):
                        actual.update(chunk)
                if actual.hexdigest() != digest.hexdigest():
                    raise OSError("staged audio changed while being published")
                os.chmod(temp, 0o444, dir_fd=object_fd, follow_symlinks=False)
                try:
                    os.link(temp, object_name, src_dir_fd=object_fd, dst_dir_fd=object_fd, follow_symlinks=False)
                    os.fsync(object_fd)
                except FileExistsError:
                    st = os.stat(object_name, dir_fd=object_fd, follow_symlinks=False)
                    if not stat.S_ISREG(st.st_mode) or st.st_size != staged.stat().st_size:
                        raise OSError("invalid existing Requiem content object") from None
                    existing = hashlib.sha256()
                    read_fd = os.open(object_name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=object_fd)
                    with os.fdopen(read_fd, "rb") as obj:
                        for chunk in iter(lambda: obj.read(1024 * 1024), b""):
                            existing.update(chunk)
                    if existing.hexdigest() != digest.hexdigest():
                        raise OSError("existing Requiem content object failed integrity check") from None
            finally:
                try:
                    os.unlink(temp, dir_fd=object_fd)
                except FileNotFoundError:
                    pass

                with final_guard():
                    _link_into_library(object_fd, object_name, library_fd, name)
                    os.fsync(library_fd)
    return str(root / artist / name)
