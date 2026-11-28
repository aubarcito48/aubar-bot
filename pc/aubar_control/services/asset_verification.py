"""Reuse SHA256 checks only while a local model's file identity stays unchanged."""
import hashlib
import json
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile

from ..paths import PROJECT_ROOT

CACHE_PATH = PROJECT_ROOT/'.venv'/'aubar-verified-assets.json'


def fingerprint(metadata, digest):
    return [metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns,
            metadata.st_dev, metadata.st_ino, digest]


def verified_asset(path, size, digest, *, cache_path=None):
    path = Path(path)
    cache_path = Path(cache_path) if cache_path is not None else CACHE_PATH
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode) or before.st_size != size:
            return False
        key = str(path.resolve())
        expected = fingerprint(before, digest)
        try:
            cached = json.loads(cache_path.read_text(encoding='utf-8'))
            records = cached.get('files', {}) if isinstance(cached, dict) and cached.get('version') == 1 else {}
            if not isinstance(records, dict):
                records = {}
        except (OSError, ValueError):
            records = {}
        if records.get(key) == expected:
            return True
        with path.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        if actual != digest or fingerprint(path.stat(), digest) != expected:
            return False
    except OSError:
        return False

    records[key] = expected
    temporary = None
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile('w', encoding='utf-8', dir=cache_path.parent,
                                prefix='aubar-verify-', delete=False) as output:
            temporary = Path(output.name)
            json.dump({'version': 1, 'files': records}, output)
        os.replace(temporary, cache_path)
    except OSError:
        # A read-only cache must not prevent a freshly verified model from working.
        pass
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
    return True
