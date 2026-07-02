import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from peershare.storage.base import StorageError
from peershare.storage.local_backend import LocalStorageBackend
from peershare.storage.peer_fallback import PeerAwareLocalBackend


class _FakeBlockchain:
    def __init__(self, nodes):
        self._nodes = nodes

    def node_list(self):
        return list(self._nodes)


def test_get_serves_from_local_cache_without_peer_lookup(tmp_path):
    local = LocalStorageBackend(root=tmp_path / "store")
    source = tmp_path / "input.bin"
    source.write_bytes(b"local content")
    content_id = local.add(str(source))

    chain = _FakeBlockchain(["127.0.0.1:5111"])
    backend = PeerAwareLocalBackend(local, chain, self_address="127.0.0.1:5111")

    dest = tmp_path / "out.bin"
    backend.get(content_id, str(dest))
    assert dest.read_bytes() == b"local content"


def test_get_raises_when_not_found_locally_and_no_peers(tmp_path):
    local = LocalStorageBackend(root=tmp_path / "store")
    chain = _FakeBlockchain(["127.0.0.1:5111"])  # only self, no peers to ask
    backend = PeerAwareLocalBackend(local, chain, self_address="127.0.0.1:5111")

    with pytest.raises(StorageError):
        backend.get("nonexistent-hash", str(tmp_path / "out.bin"))


def test_try_fetch_from_peer_rejects_mismatched_hash(tmp_path, monkeypatch):
    local = LocalStorageBackend(root=tmp_path / "store")
    chain = _FakeBlockchain(["127.0.0.1:5111", "127.0.0.1:5113"])
    backend = PeerAwareLocalBackend(local, chain, self_address="127.0.0.1:5111")

    class _FakeResponse:
        status_code = 200

        def iter_content(self, chunk_size):
            yield b"content that does not match the requested hash"

    monkeypatch.setattr(
        "peershare.storage.peer_fallback.requests.get",
        lambda *a, **k: _FakeResponse(),
    )

    dest = tmp_path / "out.bin"
    ok = backend._try_fetch_from_peer("127.0.0.1:5113", "does-not-match", str(dest))
    assert ok is False
    assert not dest.exists()


def test_has_local_and_local_path(tmp_path):
    local = LocalStorageBackend(root=tmp_path / "store")
    source = tmp_path / "input.bin"
    source.write_bytes(b"hello")
    content_id = local.add(str(source))

    chain = _FakeBlockchain(["127.0.0.1:5111"])
    backend = PeerAwareLocalBackend(local, chain, self_address="127.0.0.1:5111")

    assert backend.has_local(content_id) is True
    assert backend.has_local("missing") is False
    assert backend.local_path(content_id).read_bytes() == b"hello"
