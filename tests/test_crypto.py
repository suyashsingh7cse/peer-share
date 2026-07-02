import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from peershare.crypto import CryptoError, cleanup, decrypt_file, encrypt_file


def test_encrypt_then_decrypt_round_trip(tmp_path):
    original = tmp_path / "secret.txt"
    original.write_bytes(b"the quick brown fox jumps over the lazy dog")

    encrypted_path = encrypt_file(str(original), "correct-horse-battery-staple")
    assert os.path.exists(encrypted_path)

    decrypted_path = tmp_path / "recovered.txt"
    decrypt_file(encrypted_path, str(decrypted_path), "correct-horse-battery-staple")

    assert decrypted_path.read_bytes() == b"the quick brown fox jumps over the lazy dog"


def test_decrypt_with_wrong_key_raises(tmp_path):
    original = tmp_path / "secret.txt"
    original.write_bytes(b"some data")
    encrypted_path = encrypt_file(str(original), "right-key")

    with pytest.raises(CryptoError):
        decrypt_file(encrypted_path, str(tmp_path / "out.txt"), "wrong-key")


def test_cleanup_removes_files(tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("a")
    f2.write_text("b")
    cleanup(str(f1), str(f2), "")  # empty string should be ignored, not raise
    assert not f1.exists()
    assert not f2.exists()
