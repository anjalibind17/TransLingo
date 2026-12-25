"""Build a source-only archive. Never include credentials, logs or user data."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
files = ("server.py", "translation.py", "offline.py", "hinglish.py", "hosted.py", "pythonanywhere_wsgi.py", "requirements.txt",
         "test_hosted.py", "render_wsgi.py", "setup_email.py", "HOSTING.md", "dist/index.html",
         "dist/app.js", "dist/styles.css", "dist/stories.js", "dist/translate.js", "dist/languages.json")
with ZipFile(root / "TransLingo-beta.zip", "w", ZIP_DEFLATED) as archive:
    for name in files:
        archive.write(root / name, "translingo/" + name)
