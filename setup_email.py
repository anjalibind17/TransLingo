"""Configure the local TransLingo sender without sending a test message."""
import getpass
import json
import smtplib
import ssl
from pathlib import Path

from server import Error, normalize_email


def configure():
    path = Path(__file__).with_name("smtp.toml")
    if path.exists():
        print("smtp.toml already exists. Rename it first if you want to replace it.")
        return
    print("TransLingo email setup")
    print("Use a sender account you control. Your SMTP app password will be saved")
    print("in smtp.toml on this computer. Keep that file private.")
    sender = normalize_email(input("Sender email address: "))
    gmail = input("Use Gmail SMTP? [Y/n] ").strip().lower() in ("", "y", "yes")
    if gmail:
        host, port, username = "smtp.gmail.com", 465, sender
        print("Create an app password at https://myaccount.google.com/apppasswords")
    else:
        host = input("SMTP server hostname: ").strip()
        port = int(input("SMTP port (465 for TLS, 587 for STARTTLS): "))
        username = input("SMTP username: ").strip()
    if not host or not username or not 1 <= port <= 65535:
        raise ValueError
    password = getpass.getpass("SMTP app password (hidden): ")
    if gmail:
        password = password.replace(" ", "")
    if not password or (gmail and len(password) != 16):
        print("Check your SMTP app password. Gmail requires a 16-character app password.")
        return
    save_sender(path, host, port, username, sender, password)
    print("SMTP login verified. Return to TransLingo and click Send OTP. No restart needed.")


def save_sender(path, host, port, username, sender, password):
    context = ssl.create_default_context()
    if port == 465:
        client = smtplib.SMTP_SSL(host, port, context=context, timeout=12)
    else:
        client = smtplib.SMTP(host, port, timeout=12)
    with client:
        if port != 465:
            client.starttls(context=context)
        client.login(username, password)
    config = dict(host=host, port=port, username=username, sender=sender, password=password)
    with path.open("x", encoding="utf-8") as out:
        for key, value in config.items():
            print(key, "=", json.dumps(value, ensure_ascii=False), file=out)


if __name__ == "__main__":
    try:
        configure()
    except smtplib.SMTPAuthenticationError:
        print("SMTP login failed. Check the sender account and app password.")
    except (ValueError, Error):
        print("Check the email address, server, username and port.")
    except (OSError, smtplib.SMTPException):
        print("Setup failed. Check the SMTP connection and local file permissions.")
    except (KeyboardInterrupt, EOFError):
        print("Setup cancelled.")
