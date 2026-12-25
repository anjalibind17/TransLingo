"""Interactive local Cloud Translation setup. No keys are stored in the app."""
import os
import re
import shutil
import subprocess

import google.auth
from google.auth.exceptions import DefaultCredentialsError, GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from requests.exceptions import RequestException

import translation


def login():
    scopes = ["https://www.googleapis.com/auth/cloud-platform"]
    try:
        return google.auth.default(scopes=scopes)[0]
    except DefaultCredentialsError:
        cli = shutil.which("gcloud.cmd") or shutil.which("gcloud")
        if not cli or os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            raise
        subprocess.run([cli, "auth", "application-default", "login",
                        "--disable-quota-project"], check=True)
        return google.auth.default(scopes=scopes)[0]


def projects(credentials):
    ids = []
    params = {"filter": "lifecycleState:ACTIVE", "pageSize": 100}
    with AuthorizedSession(credentials) as session:
        while True:
            response = session.get("https://cloudresourcemanager.googleapis.com/v1/projects",
                                   params=params, timeout=12)
            response.raise_for_status()
            page = response.json()
            ids.extend(p["projectId"] for p in page.get("projects", []))
            if not page.get("nextPageToken"):
                return sorted(ids)
            params["pageToken"] = page["nextPageToken"]


def choose_project(credentials):
    if os.getenv("GOOGLE_CLOUD_PROJECT"):
        return os.environ["GOOGLE_CLOUD_PROJECT"].strip()
    try:
        ids = projects(credentials)
    except (RequestException, GoogleAuthError):
        print("Could not list projects. Enter the project ID from Google Cloud Console.")
        ids = []
    for index, name in enumerate(ids, 1):
        print(f"{index}. {name}")
    if not ids:
        print("Find your project ID at https://console.cloud.google.com/projectselector2/home/dashboard")
    choice = input("Select a number or enter a project ID: " if ids else "Project ID: ").strip()
    if choice.isdecimal() and 1 <= int(choice) <= len(ids):
        return ids[int(choice)-1]
    return choice


def configure():
    project = choose_project(login())
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        print("Use the project ID (for example my-project-123), not the display name.")
        raise ValueError("Invalid project ID")
    print("Check billing and Cloud Translation API for", project)
    print("https://console.cloud.google.com/apis/library/translate.googleapis.com?project=" + project)
    print("Cloud translation may incur charges for the test and for authorized chat history.")
    if input("Test and enable Cloud Translation for this app? [y/N] ").strip().lower() != "y":
        return
    sample = translation._cloud_translate(project, "नमस्ते दुनिया", "en")
    print("Test translation:", sample)
    if not os.getenv("GOOGLE_CLOUD_PROJECT"):
        pending = translation._project_file.with_suffix(".tmp")
        pending.write_text(project, encoding="utf-8")
        pending.replace(translation._project_file)
    print("Cloud Translation is ready. Refresh TransLingo. Restart if switching projects.")


if __name__ == "__main__":
    try:
        configure()
    except Exception as exc:
        print("Setup failed:", type(exc).__name__)
        print("Check project ID, login, API permissions and billing. Settings were not saved.")
        raise SystemExit(1)
