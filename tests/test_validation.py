import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from peershare.validation import allowed_extension, get_extension, matches_file_signature


def test_allowed_extension_accepts_known_types():
    allowed = {"txt", "pdf", "png"}
    assert allowed_extension("report.pdf", allowed) is True
    assert allowed_extension("photo.PNG", allowed) is True  # case-insensitive


def test_allowed_extension_rejects_unknown_types():
    allowed = {"txt", "pdf", "png"}
    assert allowed_extension("payload.exe", allowed) is False
    assert allowed_extension("noextension", allowed) is False


def test_get_extension():
    assert get_extension("archive.tar.gz") == "gz"
    assert get_extension("noext") == ""


def test_matches_file_signature_valid_png(tmp_path):
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"rest of file"
    f = tmp_path / "image.png"
    f.write_bytes(png_bytes)
    assert matches_file_signature(str(f), "png") is True


def test_matches_file_signature_rejects_spoofed_extension(tmp_path):
    # An executable disguised with a .png extension should fail the check.
    fake = tmp_path / "payload.png"
    fake.write_bytes(b"MZ\x90\x00this-is-not-a-png")
    assert matches_file_signature(str(fake), "png") is False


def test_matches_file_signature_txt_always_trusted(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_bytes(b"plain text has no reliable magic number")
    assert matches_file_signature(str(f), "txt") is True
