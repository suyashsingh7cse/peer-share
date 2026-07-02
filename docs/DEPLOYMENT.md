# Deployment Guide

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # edit as needed
python run.py
```

By default this starts a **coordinator** node on port 5111 using the
zero-dependency `local` storage backend — no external services required.

To run a second node as a peer (in a separate terminal):

```bash
NODE_MODE=peer PORT=5113 COORDINATOR_URL=http://127.0.0.1:5111 \
PEERSHARE_DATA_DIR=./data-peer python run.py
```

Then visit `http://127.0.0.1:5113/connect_blockchain` to join it to the
coordinator.

## Using Docker Compose

A `docker-compose.yml` is provided that starts a coordinator and one peer:

```bash
docker compose up --build
```

- Coordinator: http://localhost:5111
- Peer: http://localhost:5113

## Production Deployment

The Werkzeug development server used by `run.py` (`socketio.run(...)`) is
**not** suitable for production. For production:

1. Set a strong, stable `SECRET_KEY` via environment/secrets manager.
2. Use `eventlet` or `gevent` with `gunicorn` (Socket.IO requires an
   async-capable worker):
   ```bash
   pip install eventlet gunicorn
   gunicorn --worker-class eventlet -w 1 "peershare.app:create_app()"
   ```
   (Only a single worker is supported per Flask-SocketIO's in-memory
   node/session state, unless you add a message queue backend such as
   Redis — see the Flask-SocketIO docs on scaling.)
3. Put a reverse proxy (nginx, Caddy) in front with TLS termination —
   encryption passphrases are submitted as form fields, so this connection
   must be encrypted in any real deployment.
4. Configure `RATE_LIMIT_*` and `MAX_CONTENT_LENGTH` appropriately for
   your expected traffic.
5. If using `STORAGE_BACKEND=ipfs`, run a Kubo daemon reachable at
   `IPFS_API_URL` and ensure its API port isn't exposed publicly.

## Environment Variables

See [`.env.example`](../.env.example) for the full list of configuration
options with descriptions.
