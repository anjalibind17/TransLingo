# TransLingo on PythonAnywhere

This package runs a single WSGI worker with SQLite and six-digit email verification.
It starts with a separate database. Render and Neon accounts and messages are not imported.

## First installation

1. Upload only `TransLingo-PythonAnywhere.zip` to your PythonAnywhere home folder under **Files**.
2. In **Consoles → Bash**, run these commands. They stop if a previous installation exists.

   ```bash
   cd ~
   umask 077
   test ! -e translingo && unzip -q TransLingo-PythonAnywhere.zip && python3.13 ~/translingo/setup_pythonanywhere.py
   ```

   If the folder already exists, inspect it and back it up before replacing code.
   To resume setup after a failed install, run `python3.13 ~/translingo/setup_pythonanywhere.py`.
   Use the same Python version for setup and the web app. Python 3.11 or newer is required.

3. Choose the EU region only for an account on eu.pythonanywhere.com. Choose Gmail with an app password
   or Resend with a verified sender and API key. Enter credentials in the hidden prompt only.
   Setup checks SMTP login. Resend credentials are first used when sending an email.
   Keep `~/translingo/smtp.toml` private. To change providers, rename it privately and rerun setup.
4. In **Web → Add a new web app → Manual configuration**, select the matching Python version.
   Set **Virtualenv** to the full path printed by setup. Replace the default WSGI file contents
   with the printed Python code from `pythonanywhere_wsgi.py`. Enable **Force HTTPS**, then **Reload**.
   Leave static file mappings empty. Never serve the application folder as a static directory.
5. Visit `/healthz` on the assigned HTTPS domain. Expect `ok`. Test signup, real OTP delivery,
   sign-in after reload, password reset, and a chat before inviting others. A reload clears pending codes.

## Operations

- Run `~/.virtualenvs/translingo-pa/bin/python -m unittest test_pythonanywhere` from `~/translingo`
  to repeat tests with simulated email. Keep the web app on one worker because OTPs live in memory.
- Back up `~/translingo.sqlite3` privately before updates. Messages are not end-to-end encrypted.
- Online translation depends on provider availability and network restrictions. Heavy offline models
  and Google Cloud SDK credentials are excluded. Monitor disk space and renew the free web app before expiry.
- [PythonAnywhere Flask setup](https://help.pythonanywhere.com/pages/Flask/)
  and [free account limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/).
