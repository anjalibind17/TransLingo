import unittest
import os
from io import BytesIO
from render_wsgi import create_render_app
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hosted import create_app


class HostedTest(unittest.TestCase):
    def test_render(self):
        host = "translingo-test.onrender.com"
        folder = self.enterContext(TemporaryDirectory())
        env = dict(RENDER_EXTERNAL_HOSTNAME=host, TRANSLINGO_DB=str(Path(folder) / "db.sqlite3"),
                   RESEND_API_KEY="test", EMAIL_FROM="demo@example.org")
        self.enterContext(patch.dict(os.environ, env))
        client = create_render_app().test_client()
        self.assertEqual(client.get("/healthz").status_code, 200)
        self.assertEqual(client.get("/").status_code, 400)
        headers = {"Origin": "https://" + host, "X-Forwarded-Proto": "https"}
        with patch("server.urlopen", return_value=BytesIO(b'{"id":"demo"}')) as mail:
            result = client.post("/api/otp", base_url="http://" + host, headers=headers,
                                 json={"email": "render-test@example.org", "purpose": "register"})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(mail.call_args.args[0].full_url, "https://api.resend.com/emails")
        headers["Origin"] = "https://other.onrender.com"
        self.assertEqual(client.post("/api/state", base_url="http://" + host,
                                     headers=headers, json={}).status_code, 403)

    def test_beta(self):
        host = "sample.pythonanywhere.com"
        origin = "https://" + host
        folder = self.enterContext(TemporaryDirectory())
        database = Path(folder) / "test.sqlite3"
        client = create_app(host, database).test_client()

        def post(action, **data):
            return client.post("/api/" + action, base_url=origin, headers={"Origin": origin}, json=data)

        with client.get("/", base_url=origin) as page:
            self.assertIn(b"TransLingo", page.data)
        for filename in ("smtp.toml", "chat.sqlite3", "server.py"):
            self.assertEqual(client.get("/" + filename, base_url=origin).status_code, 404)
        self.assertEqual(client.post("/api/state", base_url=origin, json={}).status_code, 403)
        self.assertEqual(post("state").status_code, 401)
        email = "hosttest@example.org"
        with patch("server.mail_code") as mail:
            self.assertEqual(post("otp", email=email, purpose="register").status_code, 200)
            code = mail.call_args.args[2]
        signup = post("register", name="Demo", email=email, username="demo", lang="hi-Latn",
                      password="temporary-test", otp=code)
        self.assertEqual(signup.status_code, 200)
        for flag in ("Secure", "HttpOnly", "SameSite=Strict"):
            self.assertIn(flag, signup.headers["Set-Cookie"])
        self.assertEqual(post("state").json["me"]["lang"], "hi-Latn")
        self.assertEqual(post("story-post", text="Hello").status_code, 200)
        self.assertEqual(post("logout").status_code, 200)
        self.assertEqual(post("state").status_code, 401)
        client = create_app(host, database).test_client()
        self.assertEqual(post("login", email=email, password="temporary-test").status_code, 200)
        self.assertEqual(len(post("story-list").json["items"]), 1)
        with patch("server.send_email") as mail:
            self.assertEqual(post("forgot", email=email).status_code, 200)
            self.assertIn(origin + "/#reset=", mail.call_args.args[2])
