"""PythonAnywhere WSGI entry point. The database stays outside the code folder."""
import sys
from pathlib import Path

home = Path.home()
sys.path.insert(0, str(home / "translingo"))
from hosted import create_app

region = "eu." if (home / "translingo" / ".eu-region").is_file() else ""
application = create_app(home.name.lower() + "." + region + "pythonanywhere.com", home / "translingo.sqlite3")
