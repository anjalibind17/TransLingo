# TransLingo free beta

## Render demo

[Deploy to Render](https://render.com/deploy?repo=https://github.com/anjalibind17/TransLingo)

The Blueprint uses a free web service. Use test data only. SQLite accounts, stories
and chats disappear on sleep, restart or redeploy. For durable storage, mount a
persistent disk at `/var/data` on a paid instance and set `TRANSLINGO_DB` to
`/var/data/translingo.sqlite3` before registering users. Keep one instance and one
Gunicorn worker because pending verification codes live in memory.

Enter `RESEND_API_KEY` and `EMAIL_FROM` (a sender on your verified Resend domain)
in Render's private environment settings. Resend receives recipients and email
contents for signup and password reset. Never commit these settings. Use the
assigned HTTPS onrender.com URL. Check `/healthz`, then verify signup, password
reset and chat using test accounts before sharing the link.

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
