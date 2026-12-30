"""Single-worker WSGI entry point for PythonAnywhere and Render."""
import json
import os
import re
import sqlite3
import time
from http.cookies import CookieError

from flask import Flask, jsonify, request, send_from_directory

import server


def create_app(host, database, firebase_key=None):
    if not re.fullmatch(r"[a-z0-9-]+\.(?:(?:eu\.)?pythonanywhere\.com|onrender\.com)", host):
        raise ValueError("Use your PythonAnywhere or Render hostname without https://")
    origin = "https://" + host
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 900000
    if firebase_key:
        database.initialize()
    else:
        server.initialize_database(database, hosted=True)
    next_cleanup = 0

    @app.before_request
    def check_host():
        if request.endpoint == "health":
            return None
        if request.host.lower() != host:
            return jsonify(error="Invalid host"), 400

    @app.get("/healthz")
    def health():
        revision = os.environ.get("RENDER_GIT_COMMIT", "")
        if re.fullmatch("[0-9a-f]{40}", revision):
            return "ok", 200, {"X-TransLingo-Revision": revision[:7]}
        return "ok"

    @app.after_request
    def headers(response):
        response.headers.update({
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": server.CONNECT_POLICY + "default-src 'self'; img-src 'self' data:; "
                                       "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                                       "base-uri 'none'; form-action 'self'",
        })
        return response

    @app.get("/")
    @app.get("/<name>")
    def asset(name="index.html"):
        if name not in server.STATIC:
            return "", 404
        if firebase_key and name == "index.html":
            html = (server.ROOT / "dist" / name).read_text(encoding="utf-8")
            return html.replace('<html lang="en"', '<html lang="en" data-auth="firebase"', 1)
        return send_from_directory(server.ROOT / "dist", name, mimetype=server.STATIC[name])

    @app.post("/api/<action>")
    def api(action):
        nonlocal next_cleanup
        if request.headers.get("Origin") != origin or not request.is_secure:
            return jsonify(error="Use the HTTPS site to continue."), 403
        if request.mimetype != "application/json":
            return jsonify(error="JSON required"), 415
        if not 0 < (request.content_length or 0) <= (900000 if action == "story-post" else 32768):
            return jsonify(error="Invalid request size"), 400
        try:
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                raise ValueError
            json.dumps(data, ensure_ascii=False).encode()
            if firebase_key and action == "state" and not request.cookies.get("sid"):
                return jsonify(error="Sign in again."), 401
            if time.monotonic() >= next_cleanup:
                with server.connection(database) as db:
                    now = time.time()
                    db.execute("DELETE FROM stories WHERE created<=?", (int(now*1000)-server.STORY_DAY,))
                    db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
                    if not firebase_key:
                        db.execute("DELETE FROM reset_links WHERE expires<=?", (now,))
                next_cleanup = time.monotonic() + 60
            result, cookie = server.dispatch(database, action, data, request.headers.get("Cookie", ""), origin, firebase_key)
            response = jsonify(result)
            if cookie is not None:
                response.set_cookie("sid", cookie, max_age=(3600 if firebase_key else server.TTL) if cookie else 0,
                                    secure=True, httponly=True, samesite="Strict")
            return response
        except server.Error as error:
            return jsonify(error=error.args[1]), error.args[0]
        except (CookieError, ValueError, RecursionError, OverflowError):
            return jsonify(error="Invalid request"), 400
        except sqlite3.Error:
            return jsonify(error="Database unavailable. Try again."), 503

    return app
