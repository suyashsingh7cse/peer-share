"""Pluggable storage backends for PeerShare."""
from __future__ import annotations

from .base import StorageBackend, StorageError
from .ipfs_backend import IPFSStorageBackend
from .local_backend import LocalStorageBackend
from .peer_fallback import PeerAwareLocalBackend

__all__ = [
    "StorageBackend",
    "StorageError",
    "LocalStorageBackend",
    "IPFSStorageBackend",
    "PeerAwareLocalBackend",
    "create_storage_backend",
]


def create_storage_backend(config, blockchain=None, self_address: str | None = None) -> StorageBackend:
    """Factory that builds the configured storage backend.

    Keeping this in one place means switching backends is a one-line
    config change (``STORAGE_BACKEND=ipfs``) rather than a code change.

    When the backend is ``local`` and a ``blockchain``/``self_address`` are
    supplied, the backend is wrapped with :class:`PeerAwareLocalBackend` so
    that a node can fetch content it doesn't have locally from any other
    node it knows about — otherwise "local" storage would only ever be
    retrievable from whichever single node received the original upload,
    defeating the point of a decentralized network.
    """
    backend_name = config.get("STORAGE_BACKEND", "local") if hasattr(config, "get") else getattr(config, "STORAGE_BACKEND", "local")
    if backend_name == "ipfs":
        api_url = config["IPFS_API_URL"] if hasattr(config, "get") else config.IPFS_API_URL
        return IPFSStorageBackend(api_url=api_url)
    if backend_name == "local":
        root = config["LOCAL_STORAGE_DIR"] if hasattr(config, "get") else config.LOCAL_STORAGE_DIR
        local_backend = LocalStorageBackend(root=root)
        if blockchain is not None and self_address is not None:
            return PeerAwareLocalBackend(local_backend, blockchain, self_address)
        return local_backend
    raise ValueError(f"Unknown STORAGE_BACKEND: {backend_name!r}")
