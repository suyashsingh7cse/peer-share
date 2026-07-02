"""HTTP routes.

One shared blueprint serves both node modes ("coordinator" and "peer");
mode-specific behaviour (whether a peer connection to a coordinator
exists) is handled through ``current_app.extensions``.
"""
from __future__ import annotations

import logging

from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request,
    send_file,
)

from .extensions import limiter
from .services import DownloadError, UploadError, handle_download, handle_upload

logger = logging.getLogger(__name__)

bp = Blueprint("peershare", __name__)


def _blockchain():
    return current_app.extensions["blockchain"]


def _storage():
    return current_app.extensions["storage_backend"]


def _sync_chain() -> None:
    if _blockchain().replace_chain():
        logger.info("Chain replaced with a longer valid chain from a peer.")


@bp.route("/")
@bp.route("/home")
def index():
    return render_template("index.html", node_mode=current_app.config["NODE_MODE"])


@bp.route("/upload")
def upload_page():
    return render_template("upload.html", message=None)


@bp.route("/download")
def download_page():
    return render_template("download.html", message=None)


@bp.errorhandler(413)
def entity_too_large(_error):
    return render_template("upload.html", message="File too large. Max size is 16 MB."), 413


@bp.route("/add_file", methods=["POST"])
@limiter.limit(lambda: current_app.config["RATE_LIMIT_UPLOAD"])
def add_file():
    _sync_chain()

    try:
        result = handle_upload(
            uploaded_file=request.files.get("file"),
            sender=request.form.get("sender_name", "").strip(),
            receiver=request.form.get("receiver_name", "").strip(),
            passphrase=request.form.get("file_key", ""),
            upload_folder=str(current_app.config["UPLOAD_FOLDER"]),
            allowed_extensions=current_app.config["ALLOWED_EXTENSIONS"],
            storage=_storage(),
            blockchain=_blockchain(),
        )
    except UploadError as exc:
        return render_template("upload.html", message=str(exc)), 400

    message = f"File uploaded successfully. Share this hash: {result.file_hash}"
    return render_template("upload.html", message=message, file_hash=result.file_hash)


@bp.route("/retrieve_file", methods=["POST"])
@limiter.limit(lambda: current_app.config["RATE_LIMIT_DOWNLOAD"])
def retrieve_file():
    _sync_chain()

    try:
        result = handle_download(
            file_hash=request.form.get("file_hash", "").strip(),
            passphrase=request.form.get("file_key", ""),
            download_folder=str(current_app.config["DOWNLOAD_FOLDER"]),
            storage=_storage(),
            blockchain=_blockchain(),
        )
    except DownloadError as exc:
        return render_template("download.html", message=str(exc)), 400

    return send_file(result.file_path, as_attachment=True, download_name=result.download_name)


@bp.route("/content/<content_id>", methods=["GET"])
@limiter.limit(lambda: current_app.config["RATE_LIMIT_DEFAULT"])
def serve_content(content_id: str):
    """Serve raw (already-encrypted) stored content to a requesting peer.

    Used by :class:`~peershare.storage.peer_fallback.PeerAwareLocalBackend`
    so a node can fetch a blob it doesn't have locally from another node
    that does. Only meaningful when the local storage backend is active;
    content served here is always AES-encrypted ciphertext, never
    plaintext, so exposing it requires no authentication.
    """
    from .storage.peer_fallback import PeerAwareLocalBackend

    storage = _storage()
    if not isinstance(storage, PeerAwareLocalBackend) or not storage.has_local(content_id):
        return jsonify({"error": "not found"}), 404

    return send_file(storage.local_path(content_id), mimetype="application/octet-stream")


@bp.route("/get_chain", methods=["GET"])
def get_chain():
    chain = _blockchain().chain
    return jsonify({"chain": chain, "length": len(chain)}), 200


@bp.route("/connect_blockchain")
def connect_blockchain():
    peer = current_app.extensions.get("peer_connection")
    if peer is not None:
        peer.join()
    _sync_chain()
    return render_template(
        "connect_blockchain.html",
        chain=_blockchain().chain,
        nodes=len(_blockchain().nodes),
        node_mode=current_app.config["NODE_MODE"],
        connected=peer.connected if peer else True,
    )


@bp.route("/disconnect_blockchain")
def disconnect_blockchain():
    peer = current_app.extensions.get("peer_connection")
    if peer is not None:
        peer.leave()
    return render_template("index.html", node_mode=current_app.config["NODE_MODE"])


@bp.route("/health")
def health():
    return jsonify({"status": "ok", "node_mode": current_app.config["NODE_MODE"]}), 200
