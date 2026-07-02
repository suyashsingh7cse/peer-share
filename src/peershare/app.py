"""Application factory.

A single ``create_app`` builds either a coordinator node or a peer node
depending on ``config.NODE_MODE`` — replacing the two separately
maintained (and drifting) Flask apps from the original project.
"""
from __future__ import annotations

import logging

from flask import Flask

from .blockchain import Blockchain
from .config import Config
from .extensions import csrf, limiter, socketio
from .node import PeerConnection, register_coordinator_handlers
from .routes import bp as routes_bp
from .storage import create_storage_backend


def create_app(config_class: type[Config] = Config) -> Flask:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    root_dir = config_class.BASE_DIR
    app = Flask(
        __name__,
        static_folder=str(root_dir / "static"),
        template_folder=str(root_dir / "templates"),
    )
    app.config.from_object(config_class)
    config_class.ensure_directories()

    csrf.init_app(app)
    limiter.init_app(app)
    socketio.init_app(app)

    self_address = app.config["PUBLIC_URL"].split("//")[-1]
    blockchain = Blockchain(self_address=self_address)
    storage_backend = create_storage_backend(app.config, blockchain=blockchain, self_address=self_address)

    app.extensions["blockchain"] = blockchain
    app.extensions["storage_backend"] = storage_backend
    app.extensions["peer_connection"] = None

    if app.config["NODE_MODE"] == "coordinator":
        register_coordinator_handlers(socketio, blockchain)
    else:
        app.extensions["peer_connection"] = PeerConnection(
            coordinator_url=app.config["COORDINATOR_URL"],
            self_address=self_address,
            blockchain=blockchain,
        )

    app.register_blueprint(routes_bp)

    return app
