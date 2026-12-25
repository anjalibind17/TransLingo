import json
import tempfile
import threading
import unittest
from unittest.mock import patch
import server
import sqlite3
from http.client import HTTPConnection
from pathlib import Path

from server import create_server


class ChatTest(unittest.TestCase):
    def setUp(self):
        server.attempts.clear()
        server.deliveries.clear()
        server.last_request.clear()
        server.reset_requests.clear()
        server.challenges.clear()
        self.mail = self.enterContext(patch("server.mail_code"))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = create_server(0, Path(folder.name) / "test.db")
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.cookies = {}

    def post(self, who, action, expected=200, **data):
        if action in ("login","register") and "username" in data and "otp" not in data:
            email = data["username"]+"@example.com"
            data.update(email=email)
            if action == "register":
                data["otp"] = self.otp(email,action)
        client = HTTPConnection(*self.server.server_address, timeout=90 if action == "translate-local" else 10)
        client.request("POST", "/api/" + action, json.dumps(data), {
            "Content-Type": "application/json", "Cookie": self.cookies.get(who, "")})
        response = client.getresponse()
        result = json.load(response)
        client.close()
        self.assertEqual(response.status, expected, result)
        if response.getheader("Set-Cookie"):
            self.cookies[who] = response.getheader("Set-Cookie").split(";")[0]
        return result

    def otp(self,email,purpose):
        if email in server.last_request:
            server.last_request[email] -= 20
        self.post("guest","otp",email=email,purpose=purpose)
        self.assertEqual(self.mail.call_args.args[0], email)
        return self.mail.call_args.args[2]

    def test_email(self):
        email = "demo@example.com"
        creds = dict(email=email, password="temporary-test")
        signup = dict(**creds, username="demo", name="Demo", lang="hi")
        self.post("a","register",400,otp="",**signup)
        self.post("a","otp",400,email="+911234567890",purpose="register")
        code = self.otp(email,"register")
        server.last_request[email] -= 19
        self.post("a","otp",429,email=email,purpose="register")
        self.post("a","register",otp=code,**signup)
        for purpose in ("login","reset","upgrade","link"):
            self.post("b","otp",400,email=email,purpose=purpose)
        self.post("b","login",email=email.upper(),password=creds["password"])
        self.post("b","login",401,username="demo",password=creds["password"],otp="")
        self.post("b","reset",400,email=email,password="new-temporary")
        self.assertEqual(self.mail.call_count,1)
        self.assertNotIn(email,str(self.post("b","state")))
        with sqlite3.connect(self.server.database) as db:
            db.execute("DELETE FROM identities WHERE uid='@demo'")
        db.close()
        self.post("c","login",username="demo",password="temporary-test",otp="")
        self.assertEqual(self.post("c","state")["me"]["id"],"@demo")
        self.assertEqual(self.mail.call_count,1)

    def test_email_reset(self):
        from queue import Queue
        messages = Queue()
        self.enterContext(patch("server.send_email", side_effect=lambda *args: messages.put(args)))
        email = "reset@example.com"
        self.post("a","register",username="reset",password="old-password",name="Demo",lang="hi")
        self.post("guest","forgot",email="missing@example.com")
        self.assertTrue(messages.empty())
        self.post("guest","forgot",email=email)
        recipient, subject, body = messages.get(timeout=2)
        self.assertEqual(recipient,email)
        self.assertIn(f"http://127.0.0.1:{self.server.server_port}/#reset=",body)
        token = body.split("#reset=")[1].split()[0]
        self.post("guest","forgot",429,email=email)
        self.post("guest","reset",400,token="wrong",password="new-password")
        self.post("guest","reset",token=token,password="new-password")
        self.post("guest","reset",400,token=token,password="another-password")
        self.post("a","state",401)
        self.post("a","login",401,email=email,password="old-password")
        self.post("a","login",email=email,password="new-password")
        server.reset_requests.clear()
        self.post("guest","forgot",email=email)
        expired = messages.get(timeout=2)[2].split("#reset=")[1].split()[0]
        with sqlite3.connect(self.server.database) as db:
            db.execute("UPDATE reset_links SET expires=0")
        db.close()
        self.post("guest","reset",400,token=expired,password="another-password")

    def test_recovery(self):
        post = self.post
        creds = dict(username="demo", password="temporary-test")
        old = post("a", "register", name="Demo", lang="hi", **creds)["code"]
        post("b", "login", **creds)
        code = post("a", "recovery")["code"]
        new = dict(username="demo", password="changed-test")
        post("guest", "reset", 400, code=old, **new)
        post("guest", "reset", 400, code="wrong", **new)
        replacement = post("guest", "reset", code=code, **new)["code"]
        self.assertNotEqual(code, replacement)
        post("guest", "reset", 400, code=code, **new)
        for who in ("a", "b"):
            post(who, "state", 401)
        post("a", "login", 401, **creds)
        post("a", "login", **new)

    @unittest.skipUnless((server.offline.EXTENDED / "model.bin").is_file() and
                         (server.offline.MODEL / "model.bin").is_file(), "Local models not installed")
    def test_local_both_directions(self):
        for name, lang in [("alice", "av"), ("bob", "de")]:
            self.post(name, "register", username=name, name=name, password="temporary-test", lang=lang)
        self.post("alice", "invite", contact="bob")
        self.post("bob", "accept", contact="alice")
        self.post("bob", "translation-consent", contact="alice", allow=False)
        with patch("server.translation.translate") as external:
            self.post("bob", "send", contact="alice", text="What time does the bus arrive?", lang="de")
            self.post("alice", "send", contact="bob", text="tum kal kaha ja rahe ho", lang="av")
            for lang, script in [("av", "[А-Яа-я]"), ("ta", "[஀-௿]")]:
                self.post("alice", "profile", name="alice", lang=lang, auto=True, original=False)
                history = self.post("alice", "state")["conversations"]["@bob"]
                self.assertEqual(len(history), 2)
                for msg in history:
                    data = self.post("alice", "translate-local", message=msg["id"])
                    self.assertEqual(data["target"], lang)
                    self.assertRegex(data["result"] or "", script)
            external.assert_not_called()

    def test_translation_consent(self):
        post = self.post
        for name in ("alice", "bob"):
            post(name,"register",username=name,name=name,password="temporary-test",lang="hi")
        post("alice","invite",contact="bob")
        post("alice","translation-consent",403,contact="bob",allow=True)
        post("bob","accept",contact="alice")
        first = post("alice","state")
        self.assertIsNone(first["contacts"][0]["translationConsent"])
        post("alice","translation-consent",400,contact="bob",allow="yes")
        post("alice","translation-consent",contact="bob",allow=True)
        one = post("alice","state")
        self.assertFalse(one["contacts"][0]["onlineTranslation"])
        self.assertTrue(post("bob","state")["contacts"][0]["translationRequested"])
        post("bob","send",contact="alice",text="Good morning",lang="en")
        mid = post("alice","state")["conversations"]["@bob"][0]["id"]
        post("alice","translate",403,message=mid)
        with patch("server.offline.translate", return_value="नमस्ते") as local, patch("server.translation.translate") as online:
            self.assertEqual(post("alice","translate-local",message=mid)["result"], "नमस्ते")
            local.assert_called_once_with("Good morning", "en", "hi")
            online.assert_not_called()
            post("alice","translate-local",403,message=mid+1000)
        post("alice","send",contact="bob",text="Can we visit the museum tomorrow?",lang="hi")
        own = post("alice","state")["conversations"]["@bob"][-1]["id"]
        post("alice","translate",403,message=own)
        post("alice","translation-consent",contact="bob",allow=True,own=True)
        self.assertTrue(post("alice","state")["contacts"][0]["translateOwn"])
        post("alice","translate",403,message=mid)
        post("bob","translate",403,message=own)
        with patch("server.translation.translate",return_value="translated"):
            self.assertEqual(post("alice","translate",message=own)["result"],"translated")
        post("bob","translation-consent",contact="alice",allow=True)
        both = post("alice","state",version=one["version"])
        self.assertTrue(both["contacts"][0]["onlineTranslation"])
        with patch("server.translation.translate", return_value="नमस्ते") as translate:
            self.assertEqual(post("alice","translate",message=mid)["result"], "नमस्ते")
            translate.assert_called_once_with("Good morning", "hi")
        self.assertTrue(post("bob","state")["contacts"][0]["onlineTranslation"])
        post("alice","translation-consent",contact="bob",allow=False)
        post("bob","translate",403,message=mid)
        self.assertFalse(post("bob","state")["contacts"][0]["onlineTranslation"])
        post("bob","profile",name="Bob",lang="ja",auto=True,original=False)
        self.assertEqual(post("bob","state")["me"]["lang"],"ja")
        post("bob","profile",400,name="Bob",lang="invalid",auto=True,original=False)

    def test_stories(self):
        post=self.post
        post("guest","story-list",401)
        for name in ("alice","bob","carol"):
            post(name,"register",username=name,name=name,password="temporary-test",lang="hi")
        post("alice","story-post",400,text=" ")
        post("alice","story-post",400,photo="invalid")
        sid=post("alice","story-post",text="Hello!",theme=3)["id"]
        self.assertEqual(post("alice","story-list")["items"][0]["id"],sid)
        post("alice","invite",contact="bob")
        post("bob","story-open",404,id=sid)
        post("bob","accept",contact="alice")
        self.assertFalse(post("bob","story-list")["items"][0]["viewed"])
        self.assertEqual(post("bob","story-open",id=sid)["body"],"Hello!")
        self.assertTrue(post("bob","story-list")["items"][0]["viewed"])
        self.assertNotIn("viewers",post("bob","story-open",id=sid))
        self.assertEqual(post("alice","story-open",id=sid)["viewers"],["bob"])
        post("bob","story-delete",404,id=sid)
        self.assertFalse(post("carol","story-list")["items"])
        post("carol","story-open",404,id=sid)
        post("bob","block",contact="alice")
        post("bob","story-open",404,id=sid)
        post("alice","story-delete",id=sid)
        post("alice","story-open",404,id=sid)
        old=post("alice","story-post",text="expires")["id"]
        with sqlite3.connect(self.server.database) as db:
            db.execute("UPDATE stories SET created=0 WHERE id=?", (old,))
            self.assertEqual(db.execute("SELECT count(*) FROM story_views").fetchone()[0],0)
        db.close()
        post("alice","story-open",404,id=old)
        self.assertFalse(post("alice","story-list")["items"])

    def test_delete(self):
        post = self.post
        for user in ("alice", "bob", "carol"):
            post(user, "register", username=user, password="temporary-test", name=user, lang="en")
        post("alice","invite",contact="bob")
        post("bob","accept",contact="alice")
        def history(user, peer):
            return post(user,"state")["conversations"]["@"+peer]
        post("alice","send",contact="bob",text="first",lang="en")
        first=history("alice","bob")[0]["id"]
        args=dict(target="message",id=first,scope="everyone")
        post("carol","delete",403,contact="alice",**args)
        post("bob","delete",403,contact="alice",**args)
        post("bob","delete",contact="alice",target="message",id=first,scope="me")
        self.assertFalse(history("bob","alice"))
        self.assertEqual(history("alice","bob")[0]["text"],"first")
        post("alice","delete",contact="bob",**args)
        self.assertFalse(history("alice","bob"))
        post("alice","send",contact="bob",text="second",lang="en")
        post("bob","send",contact="alice",text="reply",lang="en")
        last=history("alice","bob")[-1]["id"]
        post("alice","send",contact="bob",text="late",lang="en")
        post("alice","delete",contact="bob",target="chat",id=last,scope="everyone")
        self.assertEqual([m["text"] for m in history("bob","alice")],["reply","late"])
        post("alice","delete",contact="bob",target="chat",id=last,scope="me")
        self.assertEqual([m["text"] for m in history("alice","bob")],["late"])
        post("bob","delete",contact="alice",target="chat",id=history("bob","alice")[-1]["id"],scope="me")
        self.assertTrue(post("bob","state")["contacts"][0]["cleared"])
        post("alice","send",contact="bob",text="new",lang="en")
        self.assertEqual([m["text"] for m in history("bob","alice")],["new"])

    def test_private_chat(self):
        post = self.post
        post("alice", "state", 401)
        for user in ("alice", "bob", "carol"):
            post(user, "register", username=user, password="temporary-test", name=user, lang="en")
        post("alice", "invite", contact="Bob")
        self.assertEqual(post("bob", "state")["requests"][0]["id"], "@alice")
        post("alice", "accept", 403, contact="bob")
        post("alice", "send", 403, contact="bob", text="hi", lang="en")
        post("bob", "accept", contact="@alice")
        version = post("bob", "state")["version"]
        self.assertEqual(post("bob", "state", version=version), {})
        post("alice", "send", contact="bob", text="नमस्ते", lang="hi", sender="carol")
        msg = post("bob", "state", version=version)["conversations"]["@alice"][0]
        self.assertEqual((msg["from"], msg["text"]), ("@alice", "नमस्ते"))
        self.assertEqual(msg["receipt"],0)
        ack = dict(contact="alice", ids=[msg["id"]])
        post("carol","receipt",403,level=2,**ack)
        post("alice","receipt",contact="bob",level=2,ids=ack["ids"])
        before = post("alice","state")
        self.assertEqual(before["conversations"]["@bob"][0]["receipt"],0)
        post("bob","receipt",level=1,**ack)
        delivered=post("alice","state",version=before["version"])
        self.assertEqual(delivered["conversations"]["@bob"][0]["receipt"],1)
        post("bob","receipt",level=2,**ack)
        post("bob","receipt",level=1,**ack)
        seen=post("alice","state",version=delivered["version"])
        self.assertEqual(seen["conversations"]["@bob"][0]["receipt"],2)
        post("bob", "send", contact="@alice", text="Hello!", lang="en")
        post("alice", "send", 400, contact="bob", text="x"*2001, lang="en")
        post("bob", "profile", name="Bob", lang="fr", auto=True, original=True)
        self.assertEqual(post("alice", "state")["contacts"][0]["lang"], "fr")
        self.assertEqual(post("carol", "state")["conversations"], {})
        post("carol", "state", 401, account="@bob")
        post("carol", "send", 403, contact="bob", text="test", lang="en")
        sid = self.cookies["alice"]
        post("alice", "logout")
        self.cookies["alice"] = sid
        post("alice", "state", 401)
        post("alice", "login", 401, username="alice", password="incorrect-test")
        post("alice", "login", username="alice", password="temporary-test")
        self.assertEqual(len(post("alice", "state")["conversations"]["@bob"]), 2)
        profile = dict(name="Alicia",lang="en",auto=True,original=False)
        post("alice","profile",409,username="BOB",**profile)
        post("alice","profile",400,username="a b",**profile)
        post("alice","profile",username="Alicia",**profile)
        self.assertEqual(post("alice","state")["me"]["username"],"@alicia")
        self.assertEqual(post("bob","state")["contacts"][0]["username"],"@alicia")
        post("carol","invite",404,contact="alice")
        post("carol","invite",contact="alicia")
        self.assertEqual(post("alice","state")["requests"][0]["username"],"@carol")
        post("alice","logout")
        post("alice","login",email="alice@example.com",password="temporary-test")
        self.assertEqual(len(post("alice","state")["conversations"]["@bob"]),2)
        post("bob", "block", contact="@alice")
        post("alice", "send", 403, contact="bob", text="hi", lang="en")
        self.assertEqual(post("alice", "state")["contacts"], [])
