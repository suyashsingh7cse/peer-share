"""A small proof-of-work ledger that records file-sharing events.

This is intentionally simple (it's an educational/demo chain, not a
production consensus system), but it fixes several correctness issues
found in the original implementation:

* ``replace_chain`` now actually contacts each peer at its own address
  instead of always querying itself.
* The chain and node set are protected by a lock, since Flask's
  threaded dev server (and any real WSGI server) can call into the
  blockchain from multiple request threads concurrently.
* Proof-of-work difficulty is configurable, so it doesn't have to block
  request threads for longer than necessary in a demo environment.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import asdict, dataclass

import requests

DEFAULT_DIFFICULTY_PREFIX = "000"
PEER_REQUEST_TIMEOUT = 5


@dataclass
class Block:
    index: int
    timestamp: str
    proof: int
    previous_hash: str
    sender: str
    receiver: str
    file_hash: str
    original_filename: str = ""
    content_type: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FileRecord:
    """A single file-sharing event recorded in a block."""

    sender: str
    receiver: str
    file_hash: str
    original_filename: str = ""
    content_type: str = ""


class Blockchain:
    def __init__(self, self_address: str, difficulty_prefix: str = DEFAULT_DIFFICULTY_PREFIX):
        self._lock = threading.RLock()
        self.difficulty_prefix = difficulty_prefix
        self.chain: list[dict] = []
        self.nodes: set[str] = {self_address}
        self.self_address = self_address
        self._create_block(
            proof=1,
            previous_hash="0",
            sender="N/A",
            receiver="N/A",
            file_hash="N/A",
        )

    # -- Block construction -------------------------------------------------
    def _create_block(
        self,
        proof: int,
        previous_hash: str,
        sender: str,
        receiver: str,
        file_hash: str,
        original_filename: str = "",
        content_type: str = "",
    ) -> dict:
        block = Block(
            index=len(self.chain) + 1,
            timestamp=time.strftime("%d %B %Y, %I:%M:%S %p", time.localtime()),
            proof=proof,
            previous_hash=previous_hash,
            sender=sender,
            receiver=receiver,
            file_hash=file_hash,
            original_filename=original_filename,
            content_type=content_type,
        ).to_dict()
        self.chain.append(block)
        return block

    def get_previous_block(self) -> dict:
        return self.chain[-1]

    # -- Proof of work --------------------------------------------------------
    def proof_of_work(self, previous_proof: int) -> int:
        new_proof = 1
        prefix = self.difficulty_prefix
        while True:
            digest = hashlib.sha256(str(new_proof**2 - previous_proof**2).encode()).hexdigest()
            if digest.startswith(prefix):
                return new_proof
            new_proof += 1

    @staticmethod
    def hash_block(block: dict) -> str:
        encoded_block = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

    def is_chain_valid(self, chain: list[dict]) -> bool:
        if not chain:
            return False
        previous_block = chain[0]
        for block in chain[1:]:
            if block["previous_hash"] != self.hash_block(previous_block):
                return False
            previous_proof = previous_block["proof"]
            proof = block["proof"]
            digest = hashlib.sha256(str(proof**2 - previous_proof**2).encode()).hexdigest()
            if not digest.startswith(self.difficulty_prefix):
                return False
            previous_block = block
        return True

    # -- Public API -----------------------------------------------------------
    def add_file(self, record: FileRecord) -> int:
        with self._lock:
            previous_block = self.get_previous_block()
            previous_proof = previous_block["proof"]
            proof = self.proof_of_work(previous_proof)
            previous_hash = self.hash_block(previous_block)
            block = self._create_block(
                proof=proof,
                previous_hash=previous_hash,
                sender=record.sender,
                receiver=record.receiver,
                file_hash=record.file_hash,
                original_filename=record.original_filename,
                content_type=record.content_type,
            )
            return block["index"]

    def replace_chain(self) -> bool:
        """Consensus: adopt the longest valid chain among known peers."""
        with self._lock:
            longest_chain: list[dict] | None = None
            max_length = len(self.chain)

            for node in self.nodes:
                if node == self.self_address:
                    continue
                try:
                    response = requests.get(f"http://{node}/get_chain", timeout=PEER_REQUEST_TIMEOUT)
                except requests.RequestException:
                    continue

                if response.status_code != 200:
                    continue

                payload = response.json()
                length = payload.get("length", 0)
                chain = payload.get("chain", [])
                if length > max_length and self.is_chain_valid(chain):
                    max_length = length
                    longest_chain = chain

            if longest_chain is not None:
                self.chain = longest_chain
                return True
            return False

    def add_node(self, address: str) -> None:
        with self._lock:
            self.nodes.add(address)

    def remove_node(self, address: str) -> None:
        with self._lock:
            self.nodes.discard(address)

    def node_list(self) -> list[str]:
        with self._lock:
            return sorted(self.nodes)
