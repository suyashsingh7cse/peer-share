import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from peershare.blockchain import Blockchain, FileRecord


def test_genesis_block_created():
    chain = Blockchain(self_address="127.0.0.1:5111")
    assert len(chain.chain) == 1
    assert chain.chain[0]["previous_hash"] == "0"
    assert chain.chain[0]["sender"] == "N/A"


def test_add_file_appends_block_with_correct_metadata():
    chain = Blockchain(self_address="127.0.0.1:5111")
    record = FileRecord(sender="Alice", receiver="Bob", file_hash="abc123", original_filename="doc.txt")
    index = chain.add_file(record)

    assert index == 2
    assert len(chain.chain) == 2
    new_block = chain.chain[-1]
    assert new_block["sender"] == "Alice"
    assert new_block["receiver"] == "Bob"
    assert new_block["file_hash"] == "abc123"
    assert new_block["original_filename"] == "doc.txt"


def test_chain_is_valid_after_multiple_blocks():
    chain = Blockchain(self_address="127.0.0.1:5111")
    for i in range(3):
        chain.add_file(FileRecord(sender=f"S{i}", receiver=f"R{i}", file_hash=f"hash{i}"))
    assert chain.is_chain_valid(chain.chain) is True


def test_tampered_chain_is_invalid():
    chain = Blockchain(self_address="127.0.0.1:5111")
    chain.add_file(FileRecord(sender="A", receiver="B", file_hash="h1"))
    chain.add_file(FileRecord(sender="C", receiver="D", file_hash="h2"))

    tampered = [dict(b) for b in chain.chain]
    # Mutating a block that has a successor breaks the successor's
    # previous_hash link, which is how tampering is actually detected in
    # a hash chain (the tip block alone can't self-validate until a new
    # block is built on top of it -- same property real blockchains have).
    tampered[1]["sender"] = "Mallory"
    assert chain.is_chain_valid(tampered) is False


def test_node_add_and_remove():
    chain = Blockchain(self_address="127.0.0.1:5111")
    chain.add_node("127.0.0.1:5113")
    assert "127.0.0.1:5113" in chain.nodes
    chain.remove_node("127.0.0.1:5113")
    assert "127.0.0.1:5113" not in chain.nodes


def test_hash_block_is_deterministic():
    chain = Blockchain(self_address="127.0.0.1:5111")
    block = chain.chain[0]
    assert chain.hash_block(block) == chain.hash_block(dict(block))
