"""First install from a PythonAnywhere Bash console, with no credentials in shell history."""
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    os.umask(0o077)
    root = Path(__file__).resolve().parent
    if root != Path.home() / "translingo" or sys.version_info < (3, 11):
        sys.exit("Extract to ~/translingo and run with Python 3.11 or newer.")
    os.chdir(root)
    env = Path.home() / ".virtualenvs" / "translingo-pa"
    python = env / "bin" / "python"
    if sys.prefix != str(env):
        if not python.exists():
            subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
        subprocess.run([str(python), "-m", "pip", "install", "--no-cache-dir", "-r",
                        "requirements-pythonanywhere.txt"], check=True)
        os.execv(str(python), [str(python), str(Path(__file__).resolve())])

    subprocess.run([sys.executable, "-m", "unittest", "test_pythonanywhere"], check=True)
    region = root / ".eu-region"
    if not region.exists() and input("Using eu.pythonanywhere.com? [y/N] ").strip().lower() == "y":
        region.touch()
    mail = root / "smtp.toml"
    if not mail.exists():
        method = input("Email delivery: 1 Gmail/SMTP, 2 Resend HTTPS [1] ").strip()
        if method == "2":
            from server import normalize_email
            sender = normalize_email(input("Verified Resend sender email: "))
            key = getpass.getpass("Resend API key (hidden): ").strip()
            if not key.startswith("re_") or not key.isascii() or not key.isprintable():
                sys.exit("Invalid key format. Run setup again.")
            with mail.open("x", encoding="utf-8") as out:
                out.write(f"sender = {json.dumps(sender)}\nresend_api_key = {json.dumps(key)}\n")
        else:
            subprocess.run([sys.executable, "setup_email.py"], check=True)
    if not mail.is_file():
        sys.exit("Email is not configured. Run setup again before launching.")
    mail.chmod(0o600)
    print("Web > Manual configuration > Python", f"{sys.version_info.major}.{sys.version_info.minor}")
    print("Virtualenv:", env)
    print("WSGI configuration file contents:")
    print((root / "pythonanywhere_wsgi.py").read_text(encoding="utf-8"))
    print("Enable Force HTTPS and reload. Check real email delivery before sharing.")


if __name__ == "__main__":
    main()
