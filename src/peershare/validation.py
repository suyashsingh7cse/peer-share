"""Upload validation helpers.

The original project only checked the file extension, which is trivial to
spoof (rename ``payload.exe`` to ``payload.png``). This module adds a
lightweight magic-byte check for the binary formats we accept, with no
extra system dependency (no ``libmagic`` required).
"""
from __future__ import annotations

# Signature bytes for the binary formats we accept. Text files (.txt) have
# no reliable magic number, so they're allowed by extension only, same as
# the original project — but every *binary* type we advertise support for
# is now verified against its real file signature.
_MAGIC_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "gif": (b"GIF87a", b"GIF89a"),
    "pdf": (b"%PDF-",),
}


def allowed_extension(filename: str, allowed_extensions: set[str]) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def get_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def matches_file_signature(file_path: str, extension: str) -> bool:
    """Return True if the file's leading bytes match its claimed extension.

    Extensions with no defined signature (e.g. .txt) are trusted, since
    plain text has no reliable magic number to check.
    """
    signatures = _MAGIC_SIGNATURES.get(extension)
    if not signatures:
        return True

    max_len = max(len(sig) for sig in signatures)
    with open(file_path, "rb") as fh:
        header = fh.read(max_len)

    return any(header.startswith(sig) for sig in signatures)
