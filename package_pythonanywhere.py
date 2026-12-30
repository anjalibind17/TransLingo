"""Build the upload archive from an explicit list of public source files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
files = (
    "server.py", "translation.py", "offline.py", "hinglish.py", "hosted.py",
    "pythonanywhere_wsgi.py", "requirements-pythonanywhere.txt", "test_pythonanywhere.py",
    "setup_pythonanywhere.py", "setup_email.py", "PYTHONANYWHERE.md",
    "dist/index.html", "dist/app.js", "dist/styles.css", "dist/stories.js",
    "dist/translate.js", "dist/languages.json",
)
with ZipFile(root / "TransLingo-PythonAnywhere.zip", "w", ZIP_DEFLATED) as archive:
    for name in files:
        archive.write(root / name, "translingo/" + name)
