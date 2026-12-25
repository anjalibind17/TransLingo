"""Interactive local Gmail sender configuration for TransLingo."""
import queue
import smtplib
import ssl
import threading
import tomllib
import tkinter as tk
from tkinter import ttk
from pathlib import Path

from setup_email import save_sender
from server import Error, normalize_email

root = tk.Tk()
root.title("TransLingo | Gmail Setup")
root.attributes("-topmost", True)
root.after(2000, lambda: root.attributes("-topmost", False))
root.resizable(False, False)
panel = ttk.Frame(root, padding=24)
panel.pack()
ttk.Label(panel, text="Connect a Gmail sender", font=("Segoe UI", 16, "bold")).pack(anchor="w")
ttk.Label(panel, wraplength=405, text="Use the Gmail account that will send verification codes. "
          "The app password is saved locally in smtp.toml as plain text. Keep this file private.").pack(anchor="w", pady=10)
ttk.Label(panel, text="Sender Gmail address").pack(anchor="w")
email = ttk.Entry(panel, width=54)
email.pack(fill="x", pady=5)
config_path = Path(__file__).with_name("smtp.toml")
replace = config_path.exists()
if replace:
    try:
        current = tomllib.loads(config_path.read_text(encoding="utf-8-sig"))
        if current.get("host") == "smtp.gmail.com":
            email.insert(0, current.get("username", ""))
        del current
    except (OSError, ValueError):
        pass
ttk.Label(panel, text="16-character Google app password").pack(anchor="w")
secret = ttk.Entry(panel, show="*", width=54)
secret.pack(fill="x", pady=5)
ttk.Label(panel, text="Create an app password with 2-Step Verification enabled.").pack(anchor="w")
url = ttk.Entry(panel)
url.insert(0, "https://myaccount.google.com/apppasswords")
url.configure(state="readonly")
url.pack(fill="x", pady=5)
status = ttk.Label(panel, wraplength=400, foreground="#a02b35")
status.pack(anchor="w", pady=8)
results = queue.Queue()


def connect(sender, password):
    try:
        save_sender(config_path, "smtp.gmail.com", 465, sender, sender, password, replace=replace)
    except FileExistsError:
        results.put((False, "smtp.toml already exists. It was left unchanged."))
    except smtplib.SMTPAuthenticationError as error:
        hint = {
            534: "Check Google account security alerts and create an app password for this sender.",
            535: "Create a fresh app password in the SAME Google account as the sender address above.",
            454: "Google temporarily limited sign-ins. Wait before trying again."
        }.get(error.smtp_code, "Check the sender address and Google app password.")
        results.put((False, f"Gmail login failed ({error.smtp_code}). {hint}"))
    except smtplib.SMTPServerDisconnected:
        results.put((False, "Gmail disconnected. Check the sender and app password, then retry."))
    except PermissionError:
        results.put((False, "Permission denied. Check access to the TransLingo folder and network."))
    except ssl.SSLError:
        results.put((False, "Secure connection failed. Check your system clock and network."))
    except TimeoutError:
        results.put((False, "Gmail connection timed out. Check internet access and try again."))
    except (OSError, smtplib.SMTPException, ValueError) as error:
        results.put((False, f"Setup failed ({type(error).__name__}). Check the connection and folder permissions."))
    else:
        results.put((True, "Gmail login verified. Close this window and click Send OTP in TransLingo."))


def poll():
    try:
        ok, message = results.get_nowait()
    except queue.Empty:
        root.after(150, poll)
        return
    status.configure(text=message)
    if ok:
        status.configure(foreground="#146343")
        submit.configure(text="Close", command=root.destroy)
    submit.configure(state="normal")


def start():
    try:
        sender = normalize_email(email.get())
    except Error:
        status.configure(text="Enter a valid Gmail address.")
        return
    password = "".join(secret.get().split())
    if len(password) != 16 or not password.isascii():
        status.configure(text=f"Received {len(password)} characters. Paste all 16 characters from Google App Passwords. Spaces are ignored.")
        return
    secret.delete(0, "end")
    submit.configure(state="disabled")
    status.configure(text="Checking Gmail login…")
    threading.Thread(target=connect, args=(sender, password), daemon=True).start()
    poll()


submit = ttk.Button(panel, text="Verify and replace existing email settings" if replace else "Verify Gmail login and save", command=start)
submit.pack(fill="x")
root.bind("<Return>", lambda event: submit.invoke())
if email.get():
    secret.focus_set()
else:
    email.focus_set()
root.mainloop()
