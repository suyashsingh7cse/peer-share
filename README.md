# PeerShare

**Enhancing Peer-to-Peer Networks: The Future of Decentralised File Sharing**

PeerShare is a decentralized file-sharing network: files are encrypted
client-side, stored via content-addressed storage, and every transfer is
recorded on a lightweight proof-of-work ledger that's replicated across
participating nodes. No central file server, no single point of failure
for file storage, and every transfer is auditable on the shared chain.

This started as a university final-year project and has since been
rebuilt into a production-quality, portfolio-ready codebase: a single
configurable Flask application (instead of two drifting copies), a
pluggable storage layer, CSRF/rate-limiting/file-validation hardening, a
full test suite, CI, and a modern responsive UI.

![status](https://img.shields.io/badge/status-active-brightgreen)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-black)
![license](https://img.shields.io/badge/license-MIT-informational)

---

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Folder structure](#folder-structure)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Usage](#usage)
- [Testing](#testing)
- [Deployment](#deployment)
- [Screenshots](#screenshots)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)
- [Author](#author)

---

## Features

- 🔐 **Client-side AES encryption** — files are encrypted before they're
  ever written to shared storage; only someone with the passphrase can
  decrypt them.
- 🌐 **Decentralized node network** — a coordinator node and any number of
  peer nodes discover each other over Socket.IO and stay in sync.
- ⛓️ **Proof-of-work ledger** — every upload is committed as a block
  recording sender, receiver, and content hash, replicated to the longest
  valid chain across the network.
- 🧩 **Pluggable storage backend** — ships with a zero-dependency,
  content-addressed local backend (default, so the project runs with zero
  external services) and an IPFS (Kubo) backend for real distributed
  storage.
- 🛡️ **Hardened by default** — CSRF protection, rate limiting, magic-byte
  file validation, and no pickle deserialization of network data.
- 🎨 **Modern, responsive UI** — dark/light mode, drag-and-drop upload,
  accessible forms, and a live network/ledger explorer.
- ✅ **Tested** — unit and integration tests across the blockchain,
  crypto, storage, and HTTP layers, run in CI on every push.

## Architecture

```
┌─────────────────────┐        Socket.IO        ┌─────────────────────┐
│   Coordinator node   │◄────────────────────────►│      Peer node      │
│ (bootstrap/rendez-   │   node membership sync    │ (joins an existing │
│  vous point)         │                           │  network)          │
└─────────┬────────────┘                           └─────────┬──────────┘
          │                                                    │
          │              HTTP (upload / download / chain)      │
          ▼                                                    ▼
┌────────────────────────────────────────────────────────────────────┐
│                     Shared application core                        │
│  routes → services (upload/download workflow) → crypto, storage,   │
│                                                    blockchain       │
└────────────────────────────────────────────────────────────────────┘
```

Both node modes run **the same codebase**, selected via `NODE_MODE`. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full module-by-module
breakdown, and [`docs/API.md`](docs/API.md) for the HTTP/Socket.IO API
reference.

## Technology stack

| Layer | Technology |
|---|---|
| Web framework | [Flask 3](https://flask.palletsprojects.com/) + [Flask-SocketIO](https://flask-socketio.readthedocs.io/) |
| Encryption | [pyAesCrypt](https://pypi.org/project/pyAesCrypt/) (AES-256) |
| Storage | Local content-addressed backend (default) or [IPFS](https://ipfs.tech/) via the Kubo HTTP API |
| Ledger | Custom proof-of-work chain (`src/peershare/blockchain.py`) |
| Security | Flask-WTF (CSRF), Flask-Limiter (rate limiting) |
| Frontend | Server-rendered Jinja templates, hand-written CSS (no framework), vanilla JS |
| Testing | pytest, pytest-cov |
| Lint | ruff |
| CI | GitHub Actions |

## Folder structure


```text
peer-share/
├── .github/                  # GitHub workflows and templates 
├── docs/                     # Architecture, API, deployment docs, screenshots
├── src/
│   └── peershare/            # Application package
│       ├── app.py            # Flask application factory
│       ├── blockchain.py     # Proof-of-work ledger
│       ├── config.py         # Environment-driven configuration
│       ├── crypto.py         # Encryption helpers
│       ├── extensions.py     # Shared Flask extensions
│       ├── node.py           # P2P node membership (Socket.IO)
│       ├── routes.py         # HTTP routes (blueprint)
│       ├── services.py       # Upload/download workflow (business logic)
│       ├── validation.py     # Upload validation (extension + magic bytes)
│       └── storage/          # Pluggable storage backends (local, IPFS)
├── static/                   # CSS, JavaScript, images
├── templates/                # Jinja templates
├── tests/                    # Unit and integration tests
├── Dockerfile
├── docker-compose.yml        # Two-node (coordinator + peer) local network
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── run.py                    # Entrypoint
└── README.md

```


## Getting started

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
git clone https://github.com/suyashsingh7cse/peer-share.git
cd peer-share
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then edit SECRET_KEY at minimum
```

### Run a single node

```bash
python run.py
```

By default this starts a **coordinator** node on `http://127.0.0.1:5111`
using the local storage backend — no external services required.

### Run a two-node network locally

```bash
# Terminal 1 — coordinator
NODE_MODE=coordinator PORT=5111 python run.py

# Terminal 2 — peer
NODE_MODE=peer PORT=5113 COORDINATOR_URL=http://127.0.0.1:5111 python run.py
```

Visit `http://127.0.0.1:5113/connect_blockchain` to have the peer join the
coordinator's network, then upload a file on one node and retrieve it from
the other using the returned hash and your passphrase.

Or, with Docker Compose:

```bash
docker compose up --build
```

## Configuration

All configuration is environment-driven — see [`.env.example`](.env.example)
for the full list. Key variables:

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | *(random, ephemeral)* | Flask session/CSRF signing key. **Set this in production.** |
| `NODE_MODE` | `coordinator` | `coordinator` or `peer` |
| `PORT` | `5111` (`5113` for peers) | Port to listen on |
| `COORDINATOR_URL` | `http://127.0.0.1:5111` | Only used when `NODE_MODE=peer` |
| `STORAGE_BACKEND` | `local` | `local` or `ipfs` |
| `IPFS_API_URL` | `http://127.0.0.1:5001` | Only used when `STORAGE_BACKEND=ipfs` |
| `MAX_CONTENT_LENGTH` | `16777216` (16 MB) | Max upload size in bytes |

## Usage

1. **Upload** — go to `/upload`, provide a sender name, receiver name, and
   an encryption passphrase, then choose a file. On success you'll receive
   a **file hash** — this is the pointer to your encrypted file on the
   network.
2. **Share the hash and passphrase** with the recipient through separate
   channels (never both together over the same channel).
3. **Download** — the recipient goes to `/download`, enters the hash and
   passphrase, and retrieves the decrypted original file.
4. **Inspect the network** — `/connect_blockchain` shows every node and
   every block on the shared ledger.


## Testing

PeerShare includes automated unit and integration tests covering core application functionality.

```bash
pip install -r requirements-dev.txt
pytest --cov=src/peershare --cov-report=term-missing
ruff check src tests run.py
```

The automated test suite currently includes **33 tests** covering:

- Blockchain creation, proof-of-work, consensus, and tamper detection
- AES encryption/decryption workflows and wrong-key handling
- Local and IPFS storage backend functionality
- Peer-to-peer file retrieval and synchronization
- Upload validation, including spoofed file detection
- End-to-end HTTP upload, encryption, download, and decryption workflows

## Deployment

See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for running PeerShare behind
a production WSGI server (gunicorn + eventlet) and a reverse proxy with
TLS. A ready-to-use [`Dockerfile`](Dockerfile) and
[`docker-compose.yml`](docker-compose.yml) (coordinator + peer) are
included.

## Screenshots

### 🏠 Home

The landing page introduces **PeerShare**, highlighting secure peer-to-peer file sharing with AES-256 encryption, blockchain-based transaction logging, and decentralized storage.

<p align="center">
  <img src="docs/screenshots/home.png" alt="PeerShare Home" width="900">
</p>

---

### 📤 Share a File

Upload a file by entering the sender and receiver information, selecting an encryption key, and choosing a file to securely distribute across the network.

<p align="center">
  <img src="docs/screenshots/ file-upload.png" alt="Share a File" width="700">
</p>

---

### ✅ Successful Upload

After encryption, the file is securely stored and a unique content hash is generated. This hash is shared with the recipient and is required to retrieve the encrypted file.

<p align="center">
  <img src="docs/screenshots/upload-success.png" alt="Successful Upload" width="700">
</p>

---

### 📥 Retrieve a File

Retrieve the encrypted file using the generated content hash and the correct decryption key. A successful download confirms end-to-end encryption and secure file recovery.

<p align="center">
  <img src="docs/screenshots/file-retrieved.png" alt="Retrieve File" width="700">
</p>

---

### 🌐 Network Ledger (Coordinator)

The coordinator node maintains the blockchain ledger, records encrypted file transfers, and synchronizes participating peers within the network.

<p align="center">
  <img src="docs/screenshots/network-coordinator.png" alt="Coordinator Network Ledger" width="900">
</p>

---

### 🔗 Network Ledger (Peer)

A peer node connected to the coordinator, synchronizing blockchain records and participating in decentralized file sharing across the network.

<p align="center">
  <img src="docs/screenshots/network-peer.png" alt="Peer Network Ledger" width="900">
</p>

---


## Roadmap

- [ ] Real multi-machine peer discovery (beyond localhost demo nodes)
- [ ] Optional S3-compatible storage backend
- [ ] Per-file access control / expiring share links
- [ ] WebSocket-based upload progress
- [ ] Persistent chain storage (currently in-memory per node)

## Contributing

Contributions are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for
setup, coding standards, and the PR process.

## Security

See [`SECURITY.md`](SECURITY.md) for the threat model, known limitations,
and how to report a vulnerability.

## License

Released under the [MIT License](LICENSE).


## Author

**Suyash Singh**

This project was originally developed as my B.Tech Final Year Project, titled **"Enhancing Peer-to-Peer Networks: The Future of Decentralised File Sharing,"** at **Galgotias University**.

It has since been significantly redesigned and evolved into a production-quality, open-source portfolio project featuring a modular architecture, configurable Local/IPFS storage, enhanced security, comprehensive testing, improved documentation, and deployment support.

**GitHub:** [suyashsingh7cse](https://github.com/suyashsingh7cse)  
**LinkedIn:** [Suyash Singh](https://www.linkedin.com/in/suyash-020a321a8/)