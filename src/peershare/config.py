"""
Centralized, environment-driven configuration for PeerShare.

All previously hardcoded values (paths, ports, allowed extensions, secret
keys, etc.) live here and can be overridden via environment variables,
which makes the same codebase deployable as either a *coordinator* node
or a *peer* node without duplicating any source files.
"""
from __future__ import annotations

import os
import secrets
import warnings
from pathlib import Path


def _bool_env(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration, populated from environment variables."""

    # --- Paths -----------------------------------------------------------
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    DATA_DIR = Path(os.environ.get("PEERSHARE_DATA_DIR", BASE_DIR / "data"))
    UPLOAD_FOLDER = Path(os.environ.get("UPLOAD_FOLDER", DATA_DIR / "uploads"))
    DOWNLOAD_FOLDER = Path(os.environ.get("DOWNLOAD_FOLDER", DATA_DIR / "downloads"))
    LOCAL_STORAGE_DIR = Path(os.environ.get("LOCAL_STORAGE_DIR", DATA_DIR / "storage"))

    # --- Flask core --------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        # Fall back to an ephemeral key so local/dev usage still works, but
        # make it loud that this is not suitable for production, where
        # sessions/CSRF tokens must survive process restarts.
        SECRET_KEY = secrets.token_hex(32)
        if not _bool_env("PEERSHARE_TESTING", False):
            warnings.warn(
                "SECRET_KEY is not set. Using a randomly generated, "
                "ephemeral key. Set the SECRET_KEY environment variable "
                "before deploying to production.",
                RuntimeWarning,
                stacklevel=2,
            )

    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))
    WTF_CSRF_TIME_LIMIT = None

    # --- Uploads -----------------------------------------------------------
    ALLOWED_EXTENSIONS = {"txt", "pdf", "png", "jpg", "jpeg", "gif"}
    BUFFER_SIZE = 64 * 1024

    # --- Node / networking ---------------------------------------------------
    # "coordinator": the bootstrap node other peers register with.
    # "peer": a node that joins an existing coordinator.
    NODE_MODE = os.environ.get("NODE_MODE", "coordinator")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", 5111 if NODE_MODE == "coordinator" else 5113))
    COORDINATOR_URL = os.environ.get("COORDINATOR_URL", "http://127.0.0.1:5111")
    PUBLIC_URL = os.environ.get("PUBLIC_URL", f"http://127.0.0.1:{PORT}")

    # --- Storage backend -----------------------------------------------------
    # "local": zero-dependency, content-addressed storage on local disk.
    #          This is the default so the project runs out of the box with
    #          no external services required.
    # "ipfs":  delegates to a running IPFS (Kubo) daemon's HTTP API.
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")
    IPFS_API_URL = os.environ.get("IPFS_API_URL", "http://127.0.0.1:5001")

    # --- Rate limiting -------------------------------------------------------
    RATE_LIMIT_DEFAULT = os.environ.get("RATE_LIMIT_DEFAULT", "60 per minute")
    RATE_LIMIT_UPLOAD = os.environ.get("RATE_LIMIT_UPLOAD", "10 per minute")
    RATE_LIMIT_DOWNLOAD = os.environ.get("RATE_LIMIT_DOWNLOAD", "20 per minute")

    @classmethod
    def ensure_directories(cls) -> None:
        for folder in (cls.UPLOAD_FOLDER, cls.DOWNLOAD_FOLDER, cls.LOCAL_STORAGE_DIR):
            folder.mkdir(parents=True, exist_ok=True)


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    STORAGE_BACKEND = "local"
    NODE_MODE = "coordinator"
