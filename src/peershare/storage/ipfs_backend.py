"""IPFS (Kubo) storage backend.

The original project depended on ``ipfsApi`` / ``ipfshttpclient``, both of
which are unmaintained and incompatible with modern Kubo daemons. This
backend instead talks directly to the Kubo HTTP RPC API using ``requests``,
which is actively maintained and has no extra system dependencies.
"""
from __future__ import annotations

import requests

from .base import StorageBackend, StorageError


class IPFSStorageBackend(StorageBackend):
    """Delegates storage to a running IPFS (Kubo) daemon's HTTP API."""

    def __init__(self, api_url: str, timeout: int = 30):
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

    @property
    def name(self) -> str:
        return "ipfs"

    def add(self, file_path: str) -> str:
        url = f"{self.api_url}/api/v0/add"
        try:
            with open(file_path, "rb") as fh:
                response = requests.post(url, files={"file": fh}, timeout=self.timeout)
        except requests.RequestException as exc:
            raise StorageError(f"Could not reach IPFS daemon at {self.api_url}: {exc}") from exc

        if response.status_code != 200:
            raise StorageError(f"IPFS add failed: {response.status_code} {response.text}")

        return response.json()["Hash"]

    def get(self, content_id: str, dest_path: str) -> None:
        url = f"{self.api_url}/api/v0/cat"
        try:
            response = requests.post(url, params={"arg": content_id}, timeout=self.timeout)
        except requests.RequestException as exc:
            raise StorageError(f"Could not reach IPFS daemon at {self.api_url}: {exc}") from exc

        if response.status_code != 200:
            raise StorageError(f"IPFS retrieval failed: {response.status_code} {response.text}")

        with open(dest_path, "wb") as fh:
            fh.write(response.content)
