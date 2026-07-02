"""Peer-fallback wrapper for the local storage backend.

The zero-dependency local backend (see ``local_backend.py``) stores blobs
only on the node that received the upload. On its own that would make
"decentralized file sharing" a lie for the default backend — retrieving a
file would only work from whichever single node happened to receive it.

This wrapper fixes that: on a local cache miss, it asks every other node
the blockchain knows about for the content over a small HTTP endpoint
(``GET /content/<hash>``, see ``routes.py``), caches whatever it receives
locally, and serves it. Nodes only ever exchange *already AES-encrypted*
ciphertext, so a node handing content to a peer never has anything usable
without the separately-shared passphrase.

This is deliberately simple (no chunking, no swarm-style parallel fetch,
no reputation/verification beyond the content hash itself) — it exists to
make the zero-dependency default backend genuinely peer-to-peer for a demo
network, while the IPFS backend remains the option for real distributed
storage at scale.
"""
from __future__ import annotations

import hashlib
import logging

import requests

from .base import StorageBackend, StorageError
from .local_backend import LocalStorageBackend

logger = logging.getLogger(__name__)

PEER_FETCH_TIMEOUT = 10


class PeerAwareLocalBackend(StorageBackend):
    """LocalStorageBackend, augmented with an on-demand peer fetch fallback."""

    def __init__(self, local: LocalStorageBackend, blockchain, self_address: str):
        self._local = local
        self._blockchain = blockchain
        self._self_address = self_address

    @property
    def name(self) -> str:
        return "local+peer-fallback"

    def add(self, file_path: str) -> str:
        return self._local.add(file_path)

    def get(self, content_id: str, dest_path: str) -> None:
        try:
            self._local.get(content_id, dest_path)
            return
        except StorageError:
            pass  # Not stored on this node — try peers.

        for node in self._blockchain.node_list():
            if node == self._self_address:
                continue
            if self._try_fetch_from_peer(node, content_id, dest_path):
                logger.info("Fetched content %s from peer %s", content_id, node)
                return

        raise StorageError(
            f"Content not found for id: {content_id} (checked this node and "
            f"{len(self._blockchain.node_list()) - 1} known peer(s))."
        )

    def _try_fetch_from_peer(self, node: str, content_id: str, dest_path: str) -> bool:
        url = f"http://{node}/content/{content_id}"#by suyash_singh
        try:
            response = requests.get(url, timeout=PEER_FETCH_TIMEOUT, stream=True)
        except requests.RequestException:
            return False

        if response.status_code != 200:
            return False

        sha256 = hashlib.sha256()
        with open(dest_path, "wb") as fh:
            for chunk in response.iter_content(chunk_size=1024 * 64):
                sha256.update(chunk)
                fh.write(chunk)

        if sha256.hexdigest() != content_id:
            # Integrity check: never trust a peer's bytes without verifying
            # they actually hash to the content id we asked for.
            logger.warning("Peer %s returned content that doesn't match its hash; discarding.", node)
            import os

            os.remove(dest_path)
            return False

        # Cache it locally so future requests (including from other peers)
        # don't need another network round trip.
        self._local.add(dest_path)
        return True

    def has_local(self, content_id: str) -> bool:
        return (self._local.root / content_id).is_file()

    def local_path(self, content_id: str):
        return self._local.root / content_id
