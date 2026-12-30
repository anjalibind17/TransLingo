"""Firebase email/password for hosted deployments only."""
import json
import secrets
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import server


def call(key, method, **data):
    url = "https://identitytoolkit.googleapis.com/v1/accounts:" + method + "?" + urlencode({"key": key})
    request = Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=10) as response:
            return json.load(response)
    except HTTPError as exc:
        with exc:
            try:
                message = json.load(exc)["error"]["message"].split(" : ")[0]
            except (ValueError, KeyError, TypeError):
                message = ""
        if message == "EMAIL_EXISTS" and method == "signUp":
            return None
        if message in ("EMAIL_NOT_FOUND", "INVALID_LOGIN_CREDENTIALS", "INVALID_PASSWORD", "USER_DISABLED"):
            if data.get("requestType") == "PASSWORD_RESET":
                return {}
            raise server.Error(401, "Incorrect account or password.")
        if message in ("WEAK_PASSWORD", "PASSWORD_DOES_NOT_MEET_REQUIREMENTS"):
            raise server.Error(400, "Choose a stronger password.")
        if exc.code == 429 or message.startswith("TOO_MANY_ATTEMPTS"):
            raise server.Error(429, "Too many attempts. Try again later.")
    except (OSError, ValueError):
        pass
    raise server.Error(503, "Email service unavailable. Please try again later.")


def authenticate(database, key, action, data):
    if action not in ("register", "login", "forgot"):
        raise server.Error(400, "Use the email verification or password reset link.")
    email = server.normalize_email(server.field(data, "email", 254))
    now = time.monotonic()
    with server.auth_lock:
        server.attempts[:] = [t for t in server.attempts if t > now - 60]
        if len(server.attempts) >= 20:
            raise server.Error(429, "Too many requests. Try again in a minute.")
        server.attempts.append(now)
    if action == "forgot":
        call(key, "sendOobCode", requestType="PASSWORD_RESET", email=email)
        return {}, None
    password = data.get("password")
    if not isinstance(password, str) or not (10 if action == "register" else 6) <= len(password) <= 128:
        raise server.Error(400, "Check your password length.")
    credentials = dict(email=email, password=password, returnSecureToken=True)
    account = None
    profile = None
    if action == "register":
        username = server.public_username(data)
        name, lang = server.field(data, "name"), server.language(data)
        profile = (username, name, lang)
        account = call(key, "signUp", **credentials)
    if not account:
        account = call(key, "signInWithPassword", **credentials)
    token = account["idToken"]
    user = call(key, "lookup", idToken=token)["users"][0]
    if user["email"].lower() != email or user["localId"] != account["localId"]:
        raise server.Error(401, "Please sign in again.")
    if user.get("emailVerified") is not True:
        call(key, "sendOobCode", requestType="VERIFY_EMAIL", idToken=token)
        return {"verifyEmail": True}, None

    # Check out a fresh connection only after Firebase network requests finish.
    with server.connection(database) as db:
        return start_session(db, user["localId"], email, profile)


def start_session(db, subject, email, profile):
    # Bind only to the verified provider ID. Never claim an existing profile by email.
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT uid FROM firebase_users WHERE subject=?", (subject,)).fetchone()
    if row:
        uid = row[0]
    else:
        if profile is None:
            return {"needsProfile": True}, None
        username, name, lang = profile
        uid = "@" + secrets.token_hex(16)
        if not db.execute("INSERT INTO users(id,username,name,lang) VALUES(?,?,?,?) ON CONFLICT DO NOTHING",
                          (uid, username, name, lang)).rowcount:
            raise server.Error(409, "Username taken. Choose another username.")
        if not db.execute("INSERT INTO identities VALUES(?,?) ON CONFLICT DO NOTHING", (email, uid)).rowcount:
            raise server.Error(409, "Email already linked. Contact support.")
        db.execute("INSERT INTO firebase_users VALUES(?,?)", (subject, uid))
    sid = secrets.token_urlsafe(32)
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (server.digest(sid), uid, time.time() + 3600))
    db.commit()
    return {}, sid
