# Architecture

## Overview

PeerShare is a small decentralized file-sharing network built from three
composable pieces:

```
┌─────────────────────┐        Socket.IO        ┌─────────────────────┐
│   Coordinator node   │◄────────────────────────►│      Peer node      │
│  (bootstrap/rendez-  │   node membership sync    │ (joins an existing  │
│   vous point)        │                           │  network)           │
└─────────┬────────────┘                           └─────────┬───────────┘
          │                                                    │
          │              HTTP (upload/download/chain)          │
          ▼                                                    ▼
┌────────────────────────────────────────────────────────────────────┐
│                     Shared application core                        │
│  routes → services (upload/download workflow) → {crypto, storage,  │
│                                                    blockchain}      │
└────────────────────────────────────────────────────────────────────┘
```

Both node modes run the **same codebase** (`src/peershare`), configured via
`NODE_MODE=coordinator|peer`. This replaces the original project's two
separately maintained Flask apps (`main_server/`, `client_server_1/`),
which had drifted out of sync with each other over time.

## Modules

| Module | Responsibility |
|---|---|
| `config.py` | Environment-driven configuration for both node modes |
| `app.py` | Application factory: wires extensions, blockchain, storage, routes |
| `routes.py` | HTTP endpoints (thin — delegates to `services.py`) |
| `services.py` | Upload/download business logic (single implementation, shared) |
| `blockchain.py` | Proof-of-work ledger of file-transfer events |
| `crypto.py` | AES encryption/decryption wrapper around `pyAesCrypt` |
| `validation.py` | Extension + magic-byte file validation |
| `node.py` | Socket.IO peer membership (coordinator handlers + peer client) |
| `storage/` | Pluggable content-addressed storage backends (`local`, `ipfs`) |
| `extensions.py` | Shared Flask extension instances (SocketIO, CSRF, rate limiter) |

## Data Flow

### Upload

1. Client submits `sender`, `receiver`, `file_key` (passphrase), and a file
   to `POST /add_file`.
2. `services.handle_upload`:
   - Validates the extension and (for binary types) the file's magic bytes.
   - Saves the file to a temp path under `UPLOAD_FOLDER`.
   - Encrypts it with `crypto.encrypt_file` (AES via `pyAesCrypt`).
   - Hands the encrypted blob to the active `StorageBackend.add()`, which
     returns a content ID (SHA-256 hash for local storage, or an IPFS CID).
   - Deletes the temporary plaintext/encrypted files from local disk.
3. A `FileRecord` (sender, receiver, content hash, original filename,
   content type) is appended to the blockchain via `Blockchain.add_file`,
   which performs proof-of-work and returns the new block index.

### Download

1. Client submits `file_hash` and `file_key` to `POST /retrieve_file`.
2. `services.handle_download` fetches the encrypted blob from the storage
   backend, decrypts it, and looks up the original filename from the
   blockchain record matching that hash.
3. The decrypted file is streamed back as an attachment.

### Peer Discovery & Consensus

- A peer node calls `/connect_blockchain`, which opens a Socket.IO
  connection to the coordinator and emits `add_client_node`.
- The coordinator adds the peer to its node set and broadcasts the updated
  list via a `node_list` event (a plain JSON payload — see
  [SECURITY.md](../SECURITY.md) for why this replaced `pickle`).
- Before serving upload/download/chain requests, each node calls
  `Blockchain.replace_chain()`, which polls every known peer's
  `GET /get_chain` and adopts the longest valid chain (a simplified
  longest-chain-rule consensus, matching the original project's design).

## Design Decisions

- **Storage is abstracted behind `StorageBackend`** so the project runs
  out of the box with zero external services (the `local` backend), while
  still supporting real IPFS for anyone who wants the full decentralized
  storage experience (`STORAGE_BACKEND=ipfs`).
- **The local backend is peer-aware, not just single-node.** A plain
  content-addressed local store would only ever be retrievable from
  whichever single node received the original upload — that would make
  "decentralized file sharing" true only for the ledger, not the files.
  `PeerAwareLocalBackend` (`storage/peer_fallback.py`) fixes this: on a
  local cache miss, a node asks every peer it knows about (via
  `GET /content/<hash>`) for the blob, verifies the returned bytes hash to
  the requested content ID before trusting them, and caches the result
  locally. Content exchanged this way is always the AES-encrypted
  ciphertext — a node handing a blob to a peer never exposes anything
  usable without the separately-shared passphrase.
- **The blockchain is intentionally simple** (proof-of-work, no
  sharding/BFT/etc.) — it's a demonstration of *how* a decentralized
  audit trail for file transfers could work, not a production consensus
  system. See [SECURITY.md](../SECURITY.md) for the threat model.
- **Single codebase, mode-switched by config** rather than two apps,
  because the coordinator and peer roles differ only in a small amount of
  behavior (whether they open an outbound Socket.IO connection), and
  duplicating the rest invited drift (as it did in the original project).
