"""Paste into the Web tab's WSGI configuration file on www.pythonanywhere.com."""
import sys
from pathlib import Path

home = Path.home()
sys.path.insert(0, str(home / "translingo"))
from hosted import create_app

application = create_app(home.name.lower() + ".pythonanywhere.com", home / "translingo.sqlite3")
