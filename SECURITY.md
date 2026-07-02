# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in PeerShare, please **do not** open
a public issue. Instead, email the maintainer (see repository profile) with:

- A description of the vulnerability and its potential impact
- Steps to reproduce it
- Any suggested remediation, if you have one

You should receive an acknowledgement within a few days. Once a fix is
available, a security advisory will be published and credited to you
(unless you prefer to remain anonymous).

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 2.x     | :white_check_mark: |
| 1.x     | :x: (legacy/academic prototype) |

## Threat Model & Known Limitations

PeerShare is an educational/portfolio demonstration of a decentralized
file-sharing architecture, not a hardened production system. In particular:

- **Confidentiality relies entirely on the passphrase.** There is no key
  escrow or recovery — losing the passphrase means losing the file
  permanently, and a weak passphrase is brute-forceable offline once an
  attacker has the encrypted blob.
- **The blockchain is a demonstration ledger**, not a Sybil-resistant
  consensus system. A determined attacker who controls a majority of
  known nodes can rewrite chain history. It is suitable for showing how
  transfer provenance *could* be tracked, not for adversarial environments.
- **Transport security (TLS) is the deployer's responsibility.** Run
  PeerShare behind a reverse proxy (nginx, Caddy) with HTTPS in any
  environment where the network path isn't already trusted, since
  encryption keys are submitted as form fields over HTTP(S).

## Security Fixes Applied During the 2.0 Modernization

The following issues were identified in the original academic prototype
and fixed in this release:

| Issue | Fix |
|---|---|
| Node membership was serialized with `pickle` and sent over Socket.IO, allowing remote code execution from a malicious peer | Replaced with plain JSON payloads |
| `SECRET_KEY` was regenerated randomly on every restart and never configurable | Now read from the `SECRET_KEY` environment variable, with a loud warning if unset |
| No CSRF protection on any form | Added `Flask-WTF` CSRF protection on all state-changing routes |
| No rate limiting | Added `Flask-Limiter` on upload/download endpoints |
| File type was validated by extension only | Added magic-byte signature checks for all binary file types |
| No input validation on sender/receiver/key fields | Added required-field and length validation |
| Dependency (`ipfsApi`) was unmaintained since ~2018 | Replaced with direct, actively-maintained `requests` calls to the IPFS HTTP API |
| Unpinned dependencies | All dependencies are now pinned in `requirements.txt` |
