# TransLingo free beta

## Render with Firebase Spark and Neon Free

Use a new service and an empty database for this beta. Existing SQLite accounts,
passwords and chats stay in their original database. There is no automatic migration.

1. In the [Firebase console](https://console.firebase.google.com/) create a Spark project,
   register a Web app and enable Authentication → Sign-in method → Email/Password.
   Copy the web configuration's `apiKey`. Keep the same Firebase project and database
   paired for the lifetime of the service. Set a minimum password length of 10.
2. In [Neon](https://console.neon.tech/) create a dedicated free Postgres project.
   Copy its pooled connection string including the TLS settings. Keep this URL private.
3. In [Render](https://dashboard.render.com/) choose New → Blueprint, select
   `anjalibind17/TransLingo`, branch `firebase-render`, and `render.yaml`.
   Enter `FIREBASE_WEB_API_KEY` and `DATABASE_URL` from steps 1 and 2. Review
   the Free plan before deploying. The Blueprint sets `AUTH_PROVIDER=firebase`.
   No Resend settings are needed. Never paste database credentials into chat or Git.
4. Open the assigned HTTPS onrender.com URL. Check `/healthz`, register, click the
   verification link, then return to the signup tab and re-enter your password.
   Test password reset, an invitation and chat with two test accounts. Restart the
   service and confirm both profiles and messages persist before sharing.

Firebase handles passwords and verification links. The server keeps a separate
one-hour session cookie. Existing sessions can last until expiry after a password
reset. The database stores email addresses and chat contents without end-to-end
encryption. Use non-sensitive beta data. Free services have quotas and cold starts.

To test PostgreSQL locally, install `requirements-render.txt`, set
`TEST_POSTGRES_URL` to a disposable PostgreSQL database and run
`python -m unittest test_firebase`. The test mocks Firebase and removes its own schema.

## PythonAnywhere

Use the [standard PythonAnywhere site](https://www.pythonanywhere.com/registration/register/beginner/). The supplied configuration expects the standard US domain. Your username appears in the site URL.

1. Under **Files**, upload only `TransLingo-beta.zip` into your home directory. Keep your Windows database and SMTP settings private.
2. Open **Consoles → Bash** and run these commands for a new installation.

   ```bash
   cd ~
   umask 077
   unzip -n TransLingo-beta.zip
   cd ~/translingo
   mkvirtualenv --python=/usr/bin/python3.13 translingo-beta
   pip install -r requirements.txt
   python -m unittest test_hosted
   python setup_email.py
   ```

   Use a dedicated sender account. Enter its app password only in the private console prompt. The setup checks SMTP login and creates a private smtp.toml. If login or delivery fails, leave the beta unannounced until you have a working mail provider. SMTP access can vary. No email is sent by the test suite.

3. In **Web → Add a new web app**, use the free domain, **Manual configuration**, and Python 3.13. Set the virtualenv path to the result of `echo "$VIRTUAL_ENV"` in the same console.
4. Enable **Force HTTPS**. In the Web tab open the WSGI configuration file and replace the default example with the contents of `~/translingo/pythonanywhere_wsgi.py`. Save and reload the web app. Do not map your home or project directory as static files. The app serves its own assets.
5. Visit the HTTPS URL shown in Web. Verify signup with your own test email, delivery of the reset link, and chat between two test accounts before sharing. A server reload invalidates pending OTPs. Request a new code if necessary.

## Limits

Use with a small trusted group and non-sensitive test data. Anyone with the URL can register. The Contact us email is public. Messages are stored without end-to-end encryption. The hosted database is separate at `~/translingo.sqlite3`. Expired stories become inaccessible immediately and are removed during subsequent API activity. Monitor disk space, keep private backups, and renew the free app before its monthly expiry. Plan for moderation, privacy and data deletion before a wider launch.

[Hosting limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) · [Flask setup](https://help.pythonanywhere.com/pages/Flask/) · [HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/)
