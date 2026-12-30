"""TransLingo local chat server. Run with Python 3.11+."""
import base64
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import smtplib
import ssl
import tomllib
import translation
import offline
from email.message import EmailMessage
from contextlib import closing, contextmanager
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
LANGUAGES = frozenset(json.loads((ROOT / "dist/languages.json").read_text(encoding="utf-8"))) | {"hi-Latn"}
STATIC = {"index.html": "text/html", "app.js": "text/javascript", "stories.js": "text/javascript",
          "translate.js": "text/javascript", "styles.css": "text/css", "languages.json": "application/json"}
CONNECT_POLICY = "connect-src 'self' https://translate.googleapis.com; "
TTL = 7 * 86400
auth_lock = threading.Lock()
attempts = []


class Error(Exception):
    pass


def field(data, key, limit=35):
    value = data.get(key)
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise Error(400, "Invalid " + key)
    return value.strip()


def language(data):
    lang = field(data, "lang")
    if lang not in LANGUAGES:
        raise Error(400, "Invalid language")
    return lang


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue_code(db, uid):
    code = secrets.token_hex(16)
    db.execute("INSERT OR REPLACE INTO recovery VALUES(?,?)", (uid, digest(code)))
    return {"code": "-".join(code[i:i+4] for i in range(0, len(code), 4))}


def normalize_email(value):
    value = value.strip().lower()
    local, _, domain = value.partition("@")
    if (0 < len(local) <= 64 and not local.startswith(".") and not local.endswith(".")
            and ".." not in local and re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_{}|~-]+", local)
            and "." in domain and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                      for label in domain.split("."))):
        return value
    raise Error(400, "Enter a valid email address.")


def mail_code(address, purpose, code):
    send_email(address, "TransLingo email verification",
               f"Your TransLingo code to {purpose} is {code}.\n"
               "It expires in 5 minutes. Do not share it. If you didn't request it, ignore this email.")


def send_email(address, subject, body):
    try:
        render = bool(os.environ.get("RENDER_EXTERNAL_HOSTNAME"))
        if render:
            key = os.environ.get("RESEND_API_KEY")
            sender = os.environ.get("EMAIL_FROM")
        else:
            config = tomllib.loads((ROOT / "smtp.toml").read_text(encoding="utf-8-sig"))
            key = config.get("resend_api_key")
            sender = config["sender"]
        if render or key is not None:
            if not key or not sender:
                raise Error(503, "Email verification is unavailable. Please contact the site owner.")
            payload = {"from": sender, "to": [address], "subject": subject, "text": body}
            request = Request("https://api.resend.com/emails", data=json.dumps(payload).encode(),
                              headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                       "User-Agent": "TransLingo/1.0"})
            with urlopen(request, timeout=12) as response:
                if not json.load(response).get("id"):
                    raise Error(503, "Email delivery failed.")
            return
        message = EmailMessage()
        message["From"] = config["sender"]
        message["To"] = address
        message["Subject"] = subject
        message.set_content(body)
        context = ssl.create_default_context()
        port = int(config["port"])
        if port == 465:
            client = smtplib.SMTP_SSL(config["host"], port, context=context, timeout=12)
        else:
            client = smtplib.SMTP(config["host"], port, timeout=12)
        with client:
            if port != 465:
                client.starttls(context=context)
            client.login(config["username"], config["password"])
            client.send_message(message)
    except FileNotFoundError:
        raise Error(503, "Email verification is unavailable. Please contact the site owner.")
    except smtplib.SMTPAuthenticationError:
        raise Error(503, "Email verification is unavailable. Please contact the site owner.")
    except (OSError, ValueError, KeyError, TypeError, smtplib.SMTPException):
        raise Error(503, "Could not send email. Try again later or contact the site owner.")


otp_lock = threading.Lock()
challenges = {}
deliveries = []
last_request = {}
RESEND_SECONDS = 20
reset_requests = {}


def request_reset(db, origin, data):
    address = normalize_email(field(data, "email", 254))
    with otp_lock:
        now = time.monotonic()
        for key in list(reset_requests):
            if now - reset_requests[key] >= 60:
                del reset_requests[key]
        if address in reset_requests or len(reset_requests) >= 15:
            raise Error(429, "Please wait one minute before requesting another link.")
        reset_requests[address] = now
    owner = db.execute("SELECT uid FROM identities WHERE identifier=?", (address,)).fetchone()
    if not owner:
        return
    token = secrets.token_urlsafe(32)
    link = f"{origin}/#reset={token}"
    db.execute("DELETE FROM reset_links WHERE expires<=?", (time.time(),))
    db.execute("INSERT OR REPLACE INTO reset_links VALUES(?,?,?)",
               (owner["uid"], digest(token), time.time()+900))
    db.commit()

    def deliver():
        try:
            send_email(address, "Reset your TransLingo password",
                       f"Open this link to choose a new password for TransLingo:\n\n{link}\n\n"
                       "This link works once and expires in 15 minutes. If you didn't request this, ignore this email.")
        except Error:
            print("Password reset email delivery failed. Check SMTP settings.", flush=True)

    if origin.startswith("https://"):
        deliver()  # A hosted WSGI worker may stop after responding.
    else:
        threading.Thread(target=deliver, daemon=True).start()


def request_code(data):
    address = normalize_email(field(data, "email", 254))
    purpose = field(data, "purpose")
    if purpose != "register":
        raise Error(400, "Invalid request")
    with otp_lock:
        now = time.monotonic()
        deliveries[:] = [t for t in deliveries if now-t < 60]
        for key in list(challenges):
            if now-challenges[key][0] >= 300:
                del challenges[key]
        for key in list(last_request):
            if now-last_request[key] >= RESEND_SECONDS:
                del last_request[key]
        if address in last_request:
            raise Error(429, "Please wait 20 seconds between OTP requests.")
        if len(deliveries) >= 15:
            raise Error(429, "Too many emails requested. Try again in a minute.")
        last_request[address] = now
        deliveries.append(now)
        code = f"{secrets.randbelow(1000000):06d}"
        challenges[address] = [now, purpose, code, 5]
    try:
        mail_code(address, "create an account", code)
    except Error:
        with otp_lock:
            if challenges.get(address, [None])[0] == now:
                challenges.pop(address, None)
            if last_request.get(address) == now:
                last_request.pop(address, None)
        raise


def verify_code(address, purpose, data):
    code = field(data, "otp", 6)
    with otp_lock:
        entry = challenges.get(address)
        if entry and entry[1] == purpose and entry[3] > 0 and time.monotonic()-entry[0] < 300:
            entry[3] -= 1
            if secrets.compare_digest(entry[2].encode(), code.encode()):
                del challenges[address]
                return
    raise Error(400, "Invalid or expired email code. Request a new code if needed.")


def public_username(data):
    username = "@" + field(data, "username").lower().removeprefix("@")
    if not re.fullmatch("@[a-z0-9_]{3,24}", username):
        raise Error(400, "Use 3–24 letters, digits or underscores for your username.")
    return username


def lookup_user(db, username):
    row = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    return row[0] if row else None


def authenticate(db, action, data):
    by_link = action == "reset" and "token" in data
    use_username = action == "reset" or (action == "login" and not data.get("email"))
    identity = None if use_username else normalize_email(field(data, "email", 254))
    username = public_username(data) if action == "register" or (use_username and not by_link) else None
    uid = None
    password = data.get("password")
    if not isinstance(password, str) or not 10 <= len(password) <= 128:
        raise Error(400, "Use a password of 10–128 characters.")
    with auth_lock:
        now = time.time()
        attempts[:] = [t for t in attempts if t > now - 60]
        if len(attempts) >= 20:
            raise Error(429, "Too many attempts. Try again in a minute.")
        attempts.append(now)
        if username:
            uid = lookup_user(db, username)
            if action == "register":
                if uid:
                    raise Error(409, "Username taken.")
                # A previous owner may still have this name as their internal ID.
                uid = username
                if db.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
                    uid = "@" + secrets.token_hex(16)
        if by_link:
            link_hash = digest(field(data, "token", 100))
            link = db.execute("SELECT uid FROM reset_links WHERE hash=? AND expires>?",
                              (link_hash, now)).fetchone()
            if not link:
                raise Error(400, "Invalid or expired link. Request another reset email.")
            uid = link["uid"]
        if identity:
            owner = db.execute("SELECT uid FROM identities WHERE identifier=?", (identity,)).fetchone()
            if action == "register":
                if owner:
                    raise Error(409, "This email is already registered.")
                verify_code(identity, action, data)
            else:
                uid = owner["uid"] if owner else None
        elif action == "login" and db.execute("SELECT 1 FROM identities WHERE uid=?", (uid,)).fetchone():
            raise Error(401, "Use your email address to sign in.")
        row = db.execute("SELECT salt, hash FROM users WHERE id=?", (uid,)).fetchone()
        salt = row["salt"] if row and action != "reset" else secrets.token_bytes(16)
        key = hashlib.scrypt(password.encode(), salt=salt, n=2**17, r=8, p=1, maxmem=256*1024**2)
        result = {}
        if action == "reset":
            if by_link:
                used = db.execute("DELETE FROM reset_links WHERE uid=? AND hash=? AND expires>?",
                                  (uid, link_hash, time.time()))
                if used.rowcount != 1 or not row:
                    raise Error(400, "Invalid or expired link. Request another reset email.")
            else:
                code = field(data, "code", 64).lower().replace("-", "")
                used = db.execute("DELETE FROM recovery WHERE uid=? AND hash=?", (uid, digest(code)))
                if used.rowcount != 1 or not row:
                    raise Error(400, "Invalid account or recovery code.")
                db.execute("DELETE FROM reset_links WHERE uid=?", (uid,))
            db.execute("UPDATE users SET salt=?,hash=? WHERE id=?", (salt, key, uid))
            db.execute("DELETE FROM sessions WHERE uid=?", (uid,))
            result = issue_code(db, uid)
            db.commit()
            return result, None
        if action == "register":
            if row:
                raise Error(409, "Username taken.")
            added = db.execute("INSERT OR IGNORE INTO users(id,username,name,lang,salt,hash) VALUES(?,?,?,?,?,?)",
                               (uid, username, field(data, "name"), language(data), salt, key))
            if not added.rowcount:
                raise Error(409, "Username taken.")
            db.execute("INSERT INTO identities VALUES(?,?)", (identity, uid))
            result = issue_code(db, uid)
        elif not row or not secrets.compare_digest(key, row["hash"]):
            raise Error(401, "Incorrect account or password.")
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
        db.execute("INSERT INTO sessions VALUES(?,?,?)", (digest(token), uid, now + TTL))
        db.commit()
        return result, token


def snapshot(db, uid, version):
    me = db.execute("SELECT id,username,name,lang,auto,original,revision FROM users WHERE id=?", (uid,)).fetchone()
    stamp = f"{uid}/{me['revision']}"
    if version == stamp:
        return {}
    result = dict(me=dict(me), contacts=[], requests=[], pending=[], conversations={}, version=stamp,
                  serverTranslation=True, offlineTranslation=offline.available())
    result["me"]["verified"] = bool(db.execute("SELECT 1 FROM identities WHERE uid=?", (uid,)).fetchone())
    for row in db.execute("""
        SELECT u.id,u.username,u.name,u.lang,l.sender,l.status FROM links l
        JOIN users u ON u.id=CASE WHEN l.a=? THEN l.b ELSE l.a END
        WHERE l.a=? OR l.b=?""", (uid, uid, uid)):
        user = dict(row)
        if user.pop("status") == "accepted":
            choices = db.execute("""
                SELECT uid,allowed,own FROM translation_consent
                WHERE (uid=? AND peer=?) OR (uid=? AND peer=?)""", (uid, user["id"], user["id"], uid)).fetchall()
            decisions = {who: allowed for who, allowed, own in choices}
            user["translateOwn"] = any(who == uid and allowed and own for who, allowed, own in choices)
            user["translationConsent"] = decisions.get(uid)
            user["translationRequested"] = decisions.get(user["id"]) == 1
            user["onlineTranslation"] = decisions.get(uid) == decisions.get(user["id"]) == 1
            result["contacts"].append(user)
            result["conversations"][user["id"]] = [dict(m) for m in db.execute("""
                SELECT id,sender AS "from",lang,text,ts,receipt FROM messages
                WHERE a=min(?,?) AND b=max(?,?)
                  AND (hidden & CASE WHEN a=? THEN 1 ELSE 2 END)=0
                ORDER BY id""", (uid, user["id"], uid, user["id"], uid))]
            if not result["conversations"][user["id"]]:
                user["cleared"] = bool(db.execute(
                    "SELECT 1 FROM messages WHERE a=? AND b=? LIMIT 1",
                    sorted((uid, user["id"]))).fetchone())
        else:
            result["pending" if user["sender"] == uid else "requests"].append(user)
    return result


def change(db, uid, action, data):
    affected = {uid}
    if action == "profile":
        if any(type(data.get(k)) is not bool for k in ("auto", "original")):
            raise Error(400, "Invalid preferences")
        if "username" in data:
            username = public_username(data)
            if lookup_user(db, username) not in (None, uid):
                raise Error(409, "That username is taken. Try another one.")
            db.execute("UPDATE users SET username=? WHERE id=?", (username, uid))
        db.execute("UPDATE users SET name=?,lang=?,auto=?,original=? WHERE id=?",
                   (field(data, "name"), language(data), data["auto"], data["original"], uid))
        for a, b in db.execute("SELECT a,b FROM links WHERE a=? OR b=?", (uid, uid)):
            affected.update((a, b))
    else:
        peer = "@" + field(data, "contact").lower().removeprefix("@")
        if action == "invite":
            peer = lookup_user(db, peer)
        if peer == uid or not db.execute("SELECT 1 FROM users WHERE id=?", (peer,)).fetchone():
            raise Error(404, "Enter another registered username.")
        pair = sorted((uid, peer))
        affected.add(peer)
        link = db.execute("SELECT sender,status FROM links WHERE a=? AND b=?", pair).fetchone()
        if action == "invite" and not link:
            db.execute("INSERT INTO links VALUES(?,?,?,'pending')", (*pair, uid))
        elif action in ("accept", "decline") and link and tuple(link) == (peer, "pending"):
            if action == "accept":
                db.execute("UPDATE links SET status='accepted' WHERE a=? AND b=?", pair)
            else:
                db.execute("DELETE FROM links WHERE a=? AND b=?", pair)
        elif action == "translation-consent" and link and link["status"] == "accepted":
            if type(data.get("allow")) is not bool:
                raise Error(400, "Choose whether to allow online translation.")
            db.execute("INSERT INTO translation_consent(uid,peer,allowed,own) VALUES(?,?,?,?) "
                       "ON CONFLICT(uid,peer) DO UPDATE SET allowed=excluded.allowed,own=excluded.own",
                       (uid, peer, data["allow"], data["allow"] and data.get("own") is True))
        elif action == "block" and link and link["status"] != "blocked":
            db.execute("DELETE FROM translation_consent WHERE (uid=? AND peer=?) OR (uid=? AND peer=?)",
                       (uid, peer, peer, uid))
            db.execute("UPDATE links SET status='blocked' WHERE a=? AND b=?", pair)
        elif action == "delete" and link and link["status"] == "accepted":
            scope, target, last = data.get("scope"), data.get("target"), data.get("id")
            if (scope not in ("me", "everyone") or target not in ("message", "chat")
                    or type(last) is not int or not 0 < last < 2**63):
                raise Error(400, "Invalid deletion request.")
            bit = 1 if pair[0] == uid else 2
            if not db.execute("SELECT 1 FROM messages WHERE a=? AND b=? AND id=? AND (hidden & ?)=0",
                              (*pair, last, bit)).fetchone():
                raise Error(404, "Message no longer available.")
            # The last visible ID bounds the selection so a concurrent send survives.
            match = "id=?" if target == "message" else "id<=?"
            where = " WHERE a=? AND b=? AND (hidden & ?)=0 AND " + match
            if scope == "everyone":
                changed = db.execute("UPDATE messages SET hidden=3,text=''"+where+" AND sender=?",
                                     (*pair, bit, last, uid))
                if not changed.rowcount:
                    raise Error(403, "Only your own messages can be deleted for everyone.")
            else:
                affected = {uid}
                db.execute("UPDATE messages SET text=CASE WHEN hidden=0 THEN text ELSE '' END, hidden=hidden | ?"+where,
                           (bit, *pair, bit, last))
        elif action == "receipt" and link and link["status"] == "accepted":
            ids, level = data.get("ids"), data.get("level")
            if (type(level) is not int or level not in (1, 2)
                    or not isinstance(ids, list) or not 1 <= len(ids) <= 300
                    or any(type(i) is not int or not 0 < i < 2**63 for i in ids)):
                raise Error(400, "Invalid receipt.")
            # Only the recipient can acknowledge incoming messages in this chat.
            changed = db.executemany(
                "UPDATE messages SET receipt=? WHERE id=? AND a=? AND b=? AND sender=? AND receipt<?",
                [(level, i, *pair, peer, level) for i in ids])
            if not changed.rowcount:
                return
            affected = {peer}
        elif action == "send" and link and link["status"] == "accepted":
            db.execute("INSERT INTO messages(a,b,sender,text,lang,ts) VALUES(?,?,?,?,?,?)",
                       (*pair, uid, field(data, "text", 2000), language(data), int(time.time()*1000)))
        else:
            raise Error(403, "Request unavailable. Check your conversations and invitations.")
    db.executemany("UPDATE users SET revision=revision+1 WHERE id=?", [(i,) for i in affected])


STORY_DAY = 86400000
STORY_VISIBLE = """(s.owner=:viewer OR EXISTS (
    SELECT 1 FROM links WHERE a=min(:viewer,s.owner) AND b=max(:viewer,s.owner)
    AND status='accepted')) AND s.created>:cutoff"""


def stories(db, uid, action, data):
    now = int(time.time()*1000)
    params = {"viewer": uid, "cutoff": now-STORY_DAY}
    if action == "story-list":
        rows = db.execute("""
            SELECT s.id,s.owner,s.created,u.name,
                   EXISTS(SELECT 1 FROM story_views WHERE story=s.id AND viewer=:viewer) AS viewed
            FROM stories s JOIN users u ON u.id=s.owner WHERE """ + STORY_VISIBLE +
            " ORDER BY s.id DESC", params)
        return {"items": [dict(row) for row in rows]}
    if action == "story-post":
        body, photo, theme = data.get("text",""), data.get("photo",""), data.get("theme",0)
        if (not isinstance(body,str) or len(body)>280 or not isinstance(photo,str)
                or type(theme) is not int or theme not in range(5)):
            raise Error(400, "Invalid story.")
        if not body.strip() and not photo:
            raise Error(400, "Write something or add a photo.")
        image = base64.b64decode(photo, validate=True) if photo else None
        if image is not None and (len(image)>650000 or not image.startswith(b"\xff\xd8\xff")
                                  or not image.endswith(b"\xff\xd9")):
            raise Error(400, "Choose a smaller JPEG photo.")
        count = db.execute("SELECT count(*) FROM stories WHERE owner=? AND created>?",
                           (uid, params["cutoff"])).fetchone()[0]
        if count >= 20:
            raise Error(429, "You can have up to 20 active stories.")
        row = db.execute("INSERT INTO stories(owner,created,body,photo,theme) VALUES(?,?,?,?,?) RETURNING id",
                         (uid,now,body.strip(),image,theme))
        return {"id": row.fetchone()[0]}
    sid = data.get("id")
    if type(sid) is not int or not 0 < sid < 2**63:
        raise Error(400, "Invalid story ID.")
    if action == "story-delete":
        if not db.execute("DELETE FROM stories WHERE id=? AND owner=?", (sid,uid)).rowcount:
            raise Error(404, "Story unavailable.")
        return {}
    if action != "story-open":
        raise Error(404, "Unknown action.")
    row = db.execute("SELECT s.* FROM stories s WHERE s.id=:id AND "+STORY_VISIBLE,
                     {**params,"id":sid}).fetchone()
    if not row:
        raise Error(404, "This story is no longer available.")
    item = dict(row)
    if item["photo"]:
        item["photo"] = base64.b64encode(item["photo"]).decode("ascii")
    if row["owner"] == uid:
        item["viewers"] = [v[0] for v in db.execute("""
            SELECT u.name FROM story_views v JOIN users u ON u.id=v.viewer
            WHERE v.story=? ORDER BY v.rowid DESC""", (sid,))]
    else:
        db.execute("INSERT INTO story_views(story,viewer) VALUES(?,?) ON CONFLICT DO NOTHING",(sid,uid))
    return item


class ChatServer(ThreadingHTTPServer):
    next_cleanup = 0

    def service_actions(self):
        super().service_actions()
        if time.monotonic() >= self.next_cleanup:
            self.next_cleanup = time.monotonic()+60
            try:
                with closing(sqlite3.connect(self.database,timeout=0.1)) as db, db:
                    db.execute("DELETE FROM stories WHERE created<=?", (int(time.time()*1000)-STORY_DAY,))
            except sqlite3.OperationalError:
                self.next_cleanup = time.monotonic()+5


@contextmanager
def connection(database):
    if hasattr(database, "connect"):
        with database.connect() as db:
            yield db
    else:
        with closing(sqlite3.connect(database)) as db, db:
            db.row_factory = sqlite3.Row
            yield db


def dispatch(database, action, data, cookie, origin, firebase_key=None):
    if firebase_key and action in ("otp", "register", "login", "forgot", "reset", "recovery"):
        from firebase_auth import authenticate as firebase_login
        return firebase_login(database, firebase_key, action, data)
    if action == "otp":
        request_code(data)
        return {}, None
    with connection(database) as db:
        if action == "forgot":
            request_reset(db, origin, data)
            return {}, None
        if action in ("register", "login", "reset"):
            return authenticate(db, action, data)
        cookies = SimpleCookie(cookie)
        sid = digest(cookies["sid"].value if "sid" in cookies else "")
        db.execute("BEGIN" if action in ("state","story-list","translate","translate-local") else "BEGIN IMMEDIATE")
        session = db.execute("SELECT uid FROM sessions WHERE id=? AND expires>?", (sid, time.time())).fetchone()
        if action == "logout":
            db.execute("DELETE FROM sessions WHERE id=?", (sid,))
            db.commit()
            return {}, ""
        if not session or data.get("account", session[0]) != session[0]:
            raise Error(401, "Sign in again.")
        if action in ("translate", "translate-local"):
            uid = session[0]
            mid = data.get("message")
            if type(mid) is not int or not 0 < mid < 2**63:
                raise Error(400, "Invalid message")
            if action == "translate-local":
                row = db.execute("""
                    SELECT m.text, m.lang AS source, u.lang AS target FROM messages m
                    JOIN users u ON u.id=? AND u.id IN (m.a,m.b)
                    JOIN links l ON l.a=m.a AND l.b=m.b AND l.status='accepted'
                    WHERE m.id=? AND (m.hidden & CASE WHEN m.a=u.id THEN 1 ELSE 2 END)=0
                """, (uid, mid)).fetchone()
                if not row:
                    raise Error(403, "Translation unavailable")
                db.commit()
                return {"result": offline.translate(row["text"], row["source"], row["target"]),
                        "target": row["target"]}, None
            row = db.execute("""
                SELECT m.text,u.lang FROM messages m
                JOIN users u ON u.id=? AND u.id IN (m.a,m.b)
                JOIN links l ON l.a=m.a AND l.b=m.b AND l.status='accepted'
                JOIN translation_consent x ON x.uid=u.id AND x.allowed=1
                    AND x.peer=CASE WHEN m.a=u.id THEN m.b ELSE m.a END
                LEFT JOIN translation_consent y ON y.uid=x.peer AND y.peer=x.uid
                WHERE m.id=? AND (m.hidden & CASE WHEN m.a=u.id THEN 1 ELSE 2 END)=0
                    AND (y.allowed=1 OR (x.own=1 AND m.sender=u.id))
            """, (uid, mid)).fetchone()
            if not row:
                raise Error(403, "Translation unavailable")
            db.commit()
            text, target = row["text"], row["lang"]
            result = translation.translate(text, target)
            response = {"result": result, "target": target, "cloud": translation.uses_cloud(target)}
            if not response["cloud"] and (not result or result.strip() == text.strip()):
                prepared, source = translation._prepare(text)
                if source == "hi":
                    response["prepared"] = prepared
            return response, None
        if action.startswith("story-"):
            result = stories(db, session[0], action, data)
        elif action == "recovery":
            result = issue_code(db, session[0])
        elif action == "state":
            result = snapshot(db, session[0], data.get("version"))
        else:
            change(db, session[0], action, data)
            result = {}
        db.commit()
        return result, None


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def reply(self, status, value, cookie=None, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", CONNECT_POLICY + "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        if cookie is not None:
            self.send_header("Set-Cookie", f"sid={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age={TTL if cookie else 0}")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        name = urlsplit(self.path).path[1:] or "index.html"
        if name in STATIC:
            return self.reply(200, (ROOT / "dist" / name).read_bytes(), mime=STATIC[name])
        self.reply(404, {})

    def do_POST(self):
        try:
            if self.headers.get_content_type() != "application/json":
                raise Error(415, "JSON required")
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers.get("Host", ""):
                raise Error(403, "Invalid origin")
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= (900000 if self.path == "/api/story-post" else 32768):
                raise Error(400, "Invalid request size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError
            json.dumps(data, ensure_ascii=False).encode()
            action = self.path.removeprefix("/api/")
            result, cookie = dispatch(self.server.database, action, data, self.headers.get("Cookie", ""),
                                      f"http://127.0.0.1:{self.server.server_port}")
            self.reply(200, result, cookie)
        except Error as error:
            self.reply(error.args[0], {"error": error.args[1]})
        except (ValueError, RecursionError):
            self.reply(400, {"error": "Invalid request"})
        except sqlite3.Error:
            self.reply(503, {"error": "Database unavailable. Try again."})


def initialize_database(database, *, hosted=False):
    with closing(sqlite3.connect(database)) as db:
        db.execute("PRAGMA journal_mode=DELETE" if hosted else "PRAGMA journal_mode=WAL")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,name TEXT,lang TEXT,salt BLOB,hash BLOB,
                auto INTEGER DEFAULT 1,original INTEGER DEFAULT 0,revision INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,uid TEXT,expires REAL);
            CREATE TABLE IF NOT EXISTS identities(identifier TEXT PRIMARY KEY,uid TEXT UNIQUE NOT NULL);
            CREATE TABLE IF NOT EXISTS recovery(uid TEXT PRIMARY KEY, hash TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reset_links(uid TEXT PRIMARY KEY, hash TEXT UNIQUE, expires REAL);
            CREATE TABLE IF NOT EXISTS links(a TEXT,b TEXT,sender TEXT,status TEXT,PRIMARY KEY(a,b));
            CREATE TABLE IF NOT EXISTS translation_consent(uid TEXT,peer TEXT,allowed INTEGER NOT NULL,
                PRIMARY KEY(uid,peer));
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,a TEXT,b TEXT,sender TEXT,text TEXT,lang TEXT,ts INTEGER,
                receipt INTEGER NOT NULL DEFAULT 0);
            CREATE INDEX IF NOT EXISTS history ON messages(a,b,id);
            CREATE TABLE IF NOT EXISTS stories(id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL,
                created INTEGER NOT NULL,body TEXT NOT NULL,photo BLOB,theme INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS story_expiry ON stories(created);
            CREATE TABLE IF NOT EXISTS story_views(story INTEGER,viewer TEXT,PRIMARY KEY(story,viewer));
            CREATE TRIGGER IF NOT EXISTS clean_views AFTER DELETE ON stories
                BEGIN DELETE FROM story_views WHERE story=OLD.id; END;
        """)
        if "own" not in {row[1] for row in db.execute("PRAGMA table_info(translation_consent)")}:
            db.execute("ALTER TABLE translation_consent ADD COLUMN own INTEGER NOT NULL DEFAULT 0")
        if "username" not in {row[1] for row in db.execute("PRAGMA table_info(users)")}:
            db.execute("ALTER TABLE users ADD COLUMN username TEXT")
        db.execute("UPDATE users SET username=id WHERE username IS NULL")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS public_names ON users(username)")
        if "receipt" not in {row[1] for row in db.execute("PRAGMA table_info(messages)")}:
            db.execute("ALTER TABLE messages ADD COLUMN receipt INTEGER NOT NULL DEFAULT 0")
        if "hidden" not in {row[1] for row in db.execute("PRAGMA table_info(messages)")}:
            db.execute("ALTER TABLE messages ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0")
        db.commit()


def create_server(port=8000, database=ROOT / "chat.sqlite3", host="127.0.0.1"):
    initialize_database(database)
    server = ChatServer((host, port), Handler)
    server.database = database
    return server


if __name__ == "__main__":
    import argparse
    import ipaddress
    parser = argparse.ArgumentParser()
    parser.add_argument("--lan", type=ipaddress.IPv4Address, help="PC's private Wi-Fi IPv4 address for phone testing")
    lan = parser.parse_args().lan
    if lan and not any(lan in ipaddress.ip_network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        parser.error("Use the private IPv4 address of your Wi-Fi adapter.")
    host = str(lan or "127.0.0.1")
    with create_server(host=host) as server:
        print(f"Open http://{host}:8000")
        server.serve_forever()
