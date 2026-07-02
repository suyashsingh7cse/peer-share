"""Shared Flask extension instances.

Kept in their own module (rather than instantiated inside ``app.py``) so
they can be imported without circular-import issues from routes, socket
event handlers, etc.
"""
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_socketio import SocketIO
from flask_wtf import CSRFProtect

socketio = SocketIO(cors_allowed_origins="*")
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)
