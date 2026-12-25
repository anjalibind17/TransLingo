"""Translate authorized chat messages. Cloud credentials stay on the server."""
from functools import lru_cache
import json
import logging
import os
from pathlib import Path
from hinglish import prepare as _prepare
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from deep_translator import GoogleTranslator
from deep_translator.exceptions import TooManyRequests

_slots = threading.BoundedSemaphore(3)
_deep_slot = threading.BoundedSemaphore(1)
_deep_retry_after = 0
_retry_after = 0
_project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
_project_file = Path(__file__).with_name("cloud-project.txt")
_log = logging.getLogger(__name__)


def project_id():
    global _project
    if not _project and _project_file.is_file():
        _project = _project_file.read_text(encoding="utf-8").strip()
    return _project


def uses_cloud(target):
    # Hinglish needs the existing Hindi romanization response.
    return bool(project_id()) and target != "hi-Latn"


@lru_cache(maxsize=1)
def _cloud_client(project):
    from google.cloud import translate_v3
    return translate_v3.TranslationServiceClient(client_options={"quota_project_id": project})


@lru_cache(maxsize=512)
def _cloud_translate(project, text, target):
    # Omit the source language so Google detects it independently of the profile.
    response = _cloud_client(project).translate_text(
        request={"parent": f"projects/{project}/locations/global",
                 "contents": [text], "mime_type": "text/plain",
                 "target_language_code": target},
        timeout=8, retry=None)
    result = response.translations[0].translated_text.strip()
    if not result:
        raise ValueError("Empty translation")
    return result

@lru_cache(maxsize=512)
def _deep_translate(text, source, target):
    # Cache successful translations only. The provider can echo ambiguous text.
    result = GoogleTranslator(source=source, target=target).translate(text)
    if not result or result.strip() == text.strip():
        raise ValueError("No translation")
    return result.strip()


def _try_deep(text, source, target):
    # deep-translator 1.11.4 makes blocking requests without a timeout.
    # Permit at most one outstanding worker, even after the caller stops waiting.
    if time.monotonic() < _deep_retry_after or not _deep_slot.acquire(False):
        return None
    result = None

    def run():
        global _deep_retry_after
        nonlocal result
        try:
            result = _deep_translate(text, source, target)
        except TooManyRequests:
            _deep_retry_after = time.monotonic() + 60
        except Exception:
            # Errors may contain chat text. Unsupported targets use the fallback.
            pass
        finally:
            _deep_slot.release()

    worker = threading.Thread(target=run, daemon=True)
    try:
        worker.start()
    except RuntimeError:
        _deep_slot.release()
        return None
    worker.join(timeout=3)
    return result


def _request(text, source, target):
    params = urlencode(dict(sl=source, tl=target))
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&dt=t&dt=rm&" + params
    with urlopen(url, data=urlencode({"q": text}).encode(), timeout=5) as response:
        data = json.load(response)
    parts = data[0]
    result = "".join(part[0] or "" for part in parts).strip()
    roman = "".join(part[2] or "" for part in parts if len(part) > 2).strip()
    return result, roman, data[2]


def translate(text, target):
    global _retry_after
    cloud = uses_cloud(target)
    if not _slots.acquire(timeout=1):
        return None
    try:
        lang = "hi" if target == "hi-Latn" else target
        prepared, source = _prepare(text)
        if cloud:
            try:
                return _cloud_translate(_project, prepared, target)
            except Exception as exc:
                # Provider errors may include credentials or private message text.
                _log.warning("Cloud Translation failed (%s)", type(exc).__name__)
                return None
        if target != "hi-Latn":
            translated = _try_deep(prepared, source, lang)
            if translated:
                return translated
        if time.monotonic() < _retry_after:
            return None
        result, roman, detected = _request(prepared, source, lang)
        if target == "hi-Latn":
            return roman or None
        if (lang == detected == "hi" and any(c.isascii() and c.isalpha() for c in result)
                and not any("\u0900" <= c <= "\u097f" for c in result)):
            english = _request(prepared, "hi", "en")[0]
            result = _request(english, "en", "hi")[0]
        return result or None
    except HTTPError as exc:
        if exc.code == 429:
            _retry_after = time.monotonic() + 60
    except (OSError, ValueError, TypeError, IndexError, KeyError):
        # Never log provider responses containing chat text.
        return None
    finally:
        _slots.release()
