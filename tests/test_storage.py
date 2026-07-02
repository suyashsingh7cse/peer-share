import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from peershare.storage.base import StorageError
from peershare.storage.local_backend import LocalStorageBackend


def test_local_backend_add_and_get_round_trip(tmp_path):
    backend = LocalStorageBackend(root=tmp_path / "store")
    source = tmp_path / "input.bin"
    source.write_bytes(b"hello world")

    content_id = backend.add(str(source))
    assert isinstance(content_id, str)
    assert len(content_id) == 64  # sha256 hex digest length

    dest = tmp_path / "output.bin"
    backend.get(content_id, str(dest))
    assert dest.read_bytes() == b"hello world"


def test_local_backend_same_content_same_id(tmp_path):
    backend = LocalStorageBackend(root=tmp_path / "store")
    a = tmp_path / "a.bin"
    b = tmp_path / "b.bin"
    a.write_bytes(b"identical content")
    b.write_bytes(b"identical content")

    id_a = backend.add(str(a))
    id_b = backend.add(str(b))
    assert id_a == id_b


def test_local_backend_missing_content_raises(tmp_path):
    backend = LocalStorageBackend(root=tmp_path / "store")
    with pytest.raises(StorageError):
        backend.get("nonexistent-hash", str(tmp_path / "out.bin"))


def test_local_backend_missing_source_file_raises(tmp_path):
    backend = LocalStorageBackend(root=tmp_path / "store")
    with pytest.raises(StorageError):
        backend.add(str(tmp_path / "does-not-exist.bin"))
