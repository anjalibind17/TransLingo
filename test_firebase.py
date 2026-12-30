import os
import secrets
import sqlite3
import unittest
from unittest.mock import patch

import server
from hosted import create_app


@unittest.skipUnless(os.getenv("TEST_POSTGRES_URL"), "requires a disposable PostgreSQL database")
class FirebaseTest(unittest.TestCase):
    def test_signup_and_chat(self):
        from postgres_store import Postgres
        import psycopg
        url = os.environ["TEST_POSTGRES_URL"]
        schema = "test_" + secrets.token_hex(8)
        admin = self.enterContext(psycopg.connect(url, autocommit=True))
        admin.execute("CREATE SCHEMA " + schema)
        self.addCleanup(admin.execute, "DROP SCHEMA " + schema + " CASCADE")
        store = Postgres(psycopg.conninfo.make_conninfo(url, options="-csearch_path=" + schema))
        self.addCleanup(store.pool.close)
        host = "test.onrender.com"
        origin = "https://" + host
        app = create_app(host, store, firebase_key="test")
        from psycopg_pool import PoolTimeout
        with patch.object(store.pool, "connection", side_effect=PoolTimeout("test")), \
                self.assertLogs("postgres_store", level="WARNING"):
            with store.connect() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM users").fetchone()[0], 0)
        with self.assertLogs("postgres_store", level="ERROR") as logged:
            with self.assertRaises(sqlite3.OperationalError):
                with store.connect() as db:
                    db.execute("INSERT INTO users(id,username) VALUES(?,?)", ("private-test-id", None))
        self.assertIn("stage=insert_users error=NotNullViolation sqlstate=23502", logged.output[0])
        self.assertNotIn("private-test-id", logged.output[0])
        a, b = app.test_client(), app.test_client()
        self.assertIn(b'data-auth="firebase"', a.get("/", base_url=origin).data)
        server.attempts.clear()
        verified = set()
        def firebase(key, method, **data):
            stats = store.pool.get_stats()
            self.assertEqual(stats["pool_available"], stats["pool_size"])
            if method == "lookup":
                email = data["idToken"]
                return {"users": [dict(localId=email, email=email, emailVerified=email in verified)]}
            if method == "sendOobCode":
                return {}
            if method == "signUp" and data["email"] in verified:
                return None
            return dict(idToken=data["email"], localId=data["email"])
        self.enterContext(patch("firebase_auth.call", side_effect=firebase))

        def post(client, action, status=200, **data):
            response = client.post("/api/" + action, base_url=origin, headers={"Origin": origin}, json=data)
            self.assertEqual(response.status_code, status, response.data)
            return response.json

        ids = []
        for client, name in [(a, "alice"), (b, "bobby")]:
            email = name + "@example.org"
            profile = dict(email=email, username=name, name=name, lang="hi", password="test-only-password")
            self.assertTrue(post(client, "register", **profile)["verifyEmail"])
            post(client, "state", 401)
            verified.add(email)
            self.assertTrue(post(client, "login", **profile)["needsProfile"])
            if name == "alice":
                with patch.object(store.pool, "connection", side_effect=PoolTimeout("test")), \
                        self.assertLogs("postgres_store", level="WARNING"):
                    post(client, "register", **profile)
            else:
                post(client, "register", **profile)
            ids.append(post(client, "state")["me"]["id"])
        post(a, "invite", contact="@bobby")
        post(b, "accept", contact=ids[0])
        post(a, "translation-consent", contact=ids[1], allow=True)
        post(a, "send", contact=ids[1], text="hello", lang="en")
        message = post(b, "state")["conversations"][ids[0]][0]
        post(b, "receipt", contact=ids[0], ids=[message["id"]], level=2)
        story = post(a, "story-post", text="hello")
        self.assertEqual(len(post(b, "story-list")["items"]), 1)
        post(b, "story-open", **story)
        self.assertEqual(post(a, "story-open", **story)["viewers"], ["bobby"])
        post(a, "story-delete", **story)
        post(a, "logout")
        post(a, "state", 401)
        client = create_app(host, store, firebase_key="test").test_client()
        post(client, "login", email="alice@example.org", password="test-only-password")
        chat = post(client, "state")["conversations"][ids[1]]
        self.assertEqual(chat[0]["receipt"], 2)
        post(client, "forgot", email="alice@example.org")
        post(client, "reset", 400)
        post(client, "otp", 400)
