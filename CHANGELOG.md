# Changelog

All notable changes to this project are documented here.
This project follows [Semantic Versioning](https://semver.org/).

## [2.0.0] — 2026-06-02

### Complete modernization of the original academic prototype.

#### Added
- Configurable single-codebase node (`NODE_MODE=coordinator|peer`) replacing
  two separately maintained, drifting Flask applications.
- Pluggable storage backend interface (`StorageBackend`) with a
  zero-dependency local content-addressed backend (default) and an IPFS
  (Kubo HTTP API) backend.
- **Peer-fallback for the local storage backend** (`PeerAwareLocalBackend`):
  a node that doesn't have a requested file locally now fetches it from
  another known node over `GET /content/<hash>`, with a hash-integrity
  check on the response, so the zero-dependency default backend is
  genuinely peer-to-peer instead of only retrievable from the node that
  received the original upload.
- CSRF protection (`Flask-WTF`) on all state-changing routes.
- Rate limiting (`Flask-Limiter`) on upload/download endpoints.
- Magic-byte file signature validation, in addition to extension checks.
- Structured logging throughout (replacing scattered `print()` calls).
- Original filenames are now recorded as blockchain metadata instead of
  being smuggled into file contents.
- Full pytest suite: blockchain, crypto, storage, validation, and route
  integration tests.
- GitHub Actions CI workflow (lint + test on every push/PR).
- Complete OSS repository scaffolding: README, LICENSE, SECURITY.md,
  CONTRIBUTING.md, issue/PR templates.
- Responsive, accessible, dark/light-mode UI redesign.

#### Changed
- `blockchain.py` de-duplicated into a single module shared by both node
  modes (previously copy-pasted with subtle divergences).
- `replace_chain()` (chain consensus) now actually queries each known
  peer at its own address, instead of always querying `127.0.0.1:5111`.
- Proof-of-work difficulty is now configurable rather than hardcoded.
- Configuration is fully environment-driven (`config.py`) instead of
  hardcoded paths/ports/secrets in source.

#### Fixed
- **Security:** removed `pickle` deserialization of network-supplied data
  (remote code execution risk) from peer node-list synchronization —
  replaced with JSON.
- **Security:** `SECRET_KEY` no longer regenerates on every restart;
  configurable via environment, with a clear warning if left unset.
- **Correctness:** file extension recovery on download no longer depends
  on reading the last line of decrypted file bytes (which could corrupt
  binary files); extension/filename is now sourced from chain metadata.
- Removed committed `__pycache__`, `.pyc`, `.DS_Store`, and editor-cache
  files from the repository.

#### Removed
- Deprecated `ipfsApi` dependency (unmaintained since ~2018), replaced
  with direct HTTP calls via `requests`.
- Duplicate root-level `static/`/`templates/` directories that were dead
  code (never referenced by either Flask app).

## [1.0.0] — Original academic prototype

- Initial two-server (main_server / client_server_1) proof-of-concept:
  Flask + Socket.IO + a toy proof-of-work blockchain + IPFS-backed,
  AES-encrypted file sharing.

# © Suyash Singh