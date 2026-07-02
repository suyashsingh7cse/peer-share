#!/usr/bin/env python3
"""Entrypoint for running a PeerShare node.

Usage:
    NODE_MODE=coordinator PORT=5111 python run.py
    NODE_MODE=peer PORT=5113 COORDINATOR_URL=http://127.0.0.1:5111 python run.py

See .env.example for all available configuration options.
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from peershare.app import create_app  # noqa: E402
from peershare.config import Config  # noqa: E402
from peershare.extensions import socketio  # noqa: E402

app = create_app(Config)

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    # The Werkzeug dev server is fine for local development and demos, but
    # is explicitly unsuitable for production (see docs/DEPLOYMENT.md for
    # a production WSGI setup with eventlet/gunicorn).
    socketio.run(
        app,
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=debug,
        use_reloader=False,
        allow_unsafe_werkzeug=True,
    )
