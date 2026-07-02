"""Peer-to-peer node membership over Socket.IO.

Security fix: the original implementation serialized the node set with
``pickle`` and sent it over the wire. Deserializing pickle data received
from the network is a remote-code-execution risk (a malicious or
compromised peer can send a pickle payload that executes arbitrary code
on load). This module uses plain JSON-serializable lists instead —
functionally identical, but safe to receive from an untrusted peer.
"""
from __future__ import annotations

import logging

import socketio as socketio_client_lib
from flask import request
from flask_socketio import SocketIO, emit

from .blockchain import Blockchain

logger = logging.getLogger(__name__)


def register_coordinator_handlers(socketio: SocketIO, blockchain: Blockchain) -> None:
    """Wire up Socket.IO event handlers for a coordinator node.

    The coordinator is the well-known rendezvous point peers connect to
    in order to discover the rest of the network. It maintains the
    authoritative node list for newly joining peers and broadcasts
    changes to everyone connected.
    """

    @socketio.on("connect")
    def handle_connect():
        logger.info("Client connected: %s", request.sid)

    @socketio.on("add_client_node")
    def handle_add_node(payload):
        address = payload.get("node_address")
        if not address:
            return
        blockchain.add_node(address)
        logger.info("Node registered: %s (total: %d)", address, len(blockchain.nodes))
        emit("node_list", {"nodes": blockchain.node_list()}, broadcast=True)

    @socketio.on("remove_client_node")
    def handle_remove_node(payload):
        address = payload.get("node_address")
        if not address:
            return
        blockchain.remove_node(address)
        logger.info("Node removed: %s (total: %d)", address, len(blockchain.nodes))
        emit("node_list", {"nodes": blockchain.node_list()}, broadcast=True)

    @socketio.on("disconnect")
    def handle_disconnect():
        logger.info("Client disconnected: %s", request.sid)


class PeerConnection:
    """Manages an outbound Socket.IO connection from a peer to the coordinator."""

    def __init__(self, coordinator_url: str, self_address: str, blockchain: Blockchain):
        self.coordinator_url = coordinator_url
        self.self_address = self_address
        self.blockchain = blockchain
        self.client = socketio_client_lib.Client()
        self.connected = False
        self._register_events()

    def _register_events(self) -> None:
        @self.client.event
        def connect():
            logger.info("Connected to coordinator at %s", self.coordinator_url)

        @self.client.event
        def disconnect():
            logger.info("Disconnected from coordinator")

        @self.client.on("node_list")
        def on_node_list(payload):
            nodes = payload.get("nodes", [])
            with self.blockchain._lock:  # noqa: SLF001 - intentional, same module family
                self.blockchain.nodes = set(nodes) | {self.self_address}

    def join(self) -> None:
        if self.connected:
            return
        self.client.connect(self.coordinator_url)
        self.client.emit("add_client_node", {"node_address": self.self_address})
        self.blockchain.add_node(self.self_address)
        self.connected = True

    def leave(self) -> None:
        if not self.connected:
            return
        try:
            self.client.emit("remove_client_node", {"node_address": self.self_address})
            self.client.disconnect()
        finally:
            self.connected = False
