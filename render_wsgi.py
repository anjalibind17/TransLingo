"""Render terminates TLS before forwarding requests to Gunicorn."""
import os
from pathlib import Path

from werkzeug.middleware.proxy_fix import ProxyFix

from hosted import create_app


def create_render_app():
    host = os.environ["RENDER_EXTERNAL_HOSTNAME"]
    database = Path(os.environ.get("TRANSLINGO_DB", "/tmp/translingo.sqlite3"))
    app = create_app(host, database)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1)
    return app
