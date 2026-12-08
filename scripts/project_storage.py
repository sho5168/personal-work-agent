"""Version-checked file writes and a lock shared by local workflows."""
import contextlib
import hashlib
import os
from pathlib import Path
import tempfile


def digest(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def write_checked(path, content, expected):
    path = Path(path)
    if digest(path) != expected:
        raise ValueError(f'同時更新を検出しました: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temporary = Path(f.name)
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        if digest(path) != expected:
            raise ValueError(f'保存直前の更新を検出しました: {path}')
        os.replace(temporary, path)
        if path.read_bytes() != content:
            raise ValueError(f'保存の読戻しが一致しません: {path}')
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


@contextlib.contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as f:
        f.seek(0)
        if not f.read(1):
            f.write(b'0')
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            f.seek(0)
            if os.name == "nt":
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)
