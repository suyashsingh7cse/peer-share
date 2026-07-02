# API Reference

## Base URL

### Coordinator (Local)

http://127.0.0.1:5111

### Peer (Local)

http://127.0.0.1:5113

> Replace these URLs with your deployed server URL when hosting the application online.

---
## Authentication

PeerShare does not implement user authentication because the project's primary focus is decentralized file sharing and peer-to-peer communication.

To improve security, the application includes:

- CSRF protection
- Rate limiting
- Server-side input validation
- AES encryption for shared files

All API endpoints are intended for demonstration and educational purposes.

---

## `GET /`
Landing page.

## `GET /upload`
Upload form.

## `POST /add_file`
Encrypts and shares a file.

**Form data** (`multipart/form-data`):

| Field | Type | Required | Description |
|---|---|---|---|
| `csrf_token` | string | yes | CSRF token from the rendered form |
| `sender_name` | string | yes | Display name of the sender |
| `receiver_name` | string | yes | Display name of the receiver |
| `file_key` | string | yes | Passphrase used to encrypt the file |
| `file` | file | yes | One of: `txt`, `pdf`, `png`, `jpg`, `jpeg`, `gif`, up to 16 MB |

**Responses**
- `200` — Upload succeeded; page includes the resulting file hash.
- `400` — Validation error (bad extension, spoofed content, missing fields).
- `413` — File exceeds the maximum size.
- `429` — Rate limit exceeded (default: 10/minute).
- `409` — Requested content not found
- `500` — Unexpected internal server error

## `GET /download`
Download form.

## `POST /retrieve_file`
Retrieves and decrypts a previously shared file.

**Form data:**

| Field | Type | Required | Description |
|---|---|---|---|
| `csrf_token` | string | yes | CSRF token from the rendered form |
| `file_hash` | string | yes | Content hash returned at upload time |
| `file_key` | string | yes | The passphrase used to encrypt the file |

**Responses**
- `200` — Returns the decrypted file as an attachment.
- `400` — Missing/invalid hash or key, or decryption failed (wrong key).
- `429` — Rate limit exceeded (default: 20/minute).

## `GET /content/<content_id>`
Internal, node-to-node endpoint: serves raw (already AES-encrypted) stored
content by hash if this node has it locally. Used by
`PeerAwareLocalBackend` so a node can fetch a blob it doesn't have from a
peer that does — this is what makes the default `local` storage backend
genuinely peer-to-peer rather than single-node. Returns `404` if not held
locally by this node.

## `GET /get_chain`
Returns the full blockchain as seen by this node.

**Response**
```json
{
  "chain": [
    {
      "index": 1,
      "timestamp": "02 July 2026, 02:33:10 AM",
      "proof": 533,
      "previous_hash": "0",
      "sender": "N/A",
      "receiver": "N/A",
      "file_hash": "N/A",
      "original_filename": "",
      "content_type": ""
    }
  ],
  "length": 1
}
```

## `GET /connect_blockchain`
Renders the network explorer. On a **peer** node, also opens (or confirms)
the Socket.IO connection to the coordinator and triggers a chain sync.

## `GET /disconnect_blockchain`
Peer-only: closes the Socket.IO connection to the coordinator and removes
this node from the coordinator's node list.

## `GET /health`
Liveness/readiness probe.

**Response**
```json
{ 
  "status": "ok",
  "node_mode": "coordinator",
  "storage_backend": "local",
  "connected_nodes": 2,
  "blockchain_height": 6 
}
```

## Socket.IO Events (coordinator ⇄ peer)

| Event | Direction | Payload | Purpose |
|---|---|---|---|
| `add_client_node` | peer → coordinator | `{"node_address": "host:port"}` | Register a peer |
| `remove_client_node` | peer → coordinator | `{"node_address": "host:port"}` | Deregister a peer |
| `node_list` | coordinator → all | `{"nodes": ["host:port", ...]}` | Broadcast current node set |
