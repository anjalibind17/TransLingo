"""Run without real credentials, external mail or access to the live database."""
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

import server


class PythonAnywhereTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"RENDER_EXTERNAL_HOSTNAME": ""}))
        self.enterContext(patch.object(sys, "path", sys.path.copy()))
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())) / "demo"
        (self.home / "translingo").mkdir(parents=True)
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        server.attempts.clear()
        server.last_request.clear()
        server.challenges.clear()

    def app(self):
        return runpy.run_path(str(Path(__file__).with_name("pythonanywhere_wsgi.py")))["application"]

    def test_signup(self):
        client = self.app().test_client()
        origin = "https://demo.pythonanywhere.com"

        def post(action, **data):
            return client.post("/api/" + action, json=data, base_url=origin, headers={"Origin": origin})

        page = client.get("/", base_url=origin)
        self.assertIn(b"verify-step", page.data)
        self.assertNotIn(b'data-auth="firebase"', page.data)
        for name in server.STATIC:
            with client.get("/" + name, base_url=origin) as response:
                self.assertEqual(response.status_code, 200)
        page.close()
        for name in ("smtp.toml", "translingo.sqlite3", "server.py", ".env"):
            self.assertEqual(client.get("/" + name, base_url=origin).status_code, 404)
        profile = dict(email="tester@example.org", username="demo", name="Demo",
                       password="test-password", lang="hi-Latn")
        self.assertEqual(post("register", **profile).status_code, 400)
        with patch("server.mail_code") as mail:
            self.assertEqual(post("otp", purpose="register", email=profile["email"]).status_code, 200)
            code = mail.call_args.args[2]
        self.assertRegex(code, r"^\d{6}$")
        wrong = "000000" if code != "000000" else "111111"
        self.assertEqual(post("register", otp=wrong, **profile).status_code, 400)
        self.assertEqual(post("state").status_code, 401)
        self.assertEqual(post("register", otp=code, **profile).status_code, 200)
        self.assertEqual(post("state").json["me"]["username"], "@demo")
        self.assertEqual(post("logout").status_code, 200)
        client = self.app().test_client()
        self.assertEqual(post("login", email=profile["email"], password=profile["password"]).status_code, 200)

    def test_eu(self):
        (self.home / "translingo" / ".eu-region").touch()
        client = self.app().test_client()
        with client.get("/", base_url="https://demo.eu.pythonanywhere.com") as page:
            self.assertEqual(page.status_code, 200)

    def test_mail(self):
        with patch.object(server, "ROOT", self.home):
            config = self.home / "smtp.toml"
            config.write_text('sender="test@example.org"\nresend_api_key="re_test"')
            with patch("server.urlopen", return_value=BytesIO(b'{"id":"demo"}')) as send:
                server.mail_code("demo@example.org", "register", "012345")
                self.assertIn("012345", json.loads(send.call_args.args[0].data)["text"])
            config.write_text('sender="test@example.org"\nhost="smtp.gmail.com"\nport=465\n'
                              'username="test@example.org"\npassword="dummy"')
            with patch("server.smtplib.SMTP_SSL") as smtp:
                server.mail_code("demo@example.org", "register", "012345")
                smtp.return_value.send_message.assert_called_once()
