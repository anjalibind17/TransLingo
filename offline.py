"""Local CPU translation. Inference never calls a network provider."""
from functools import lru_cache
import json
from pathlib import Path
import re
import threading

from hinglish import matches_target, prepare, romanize

MODEL = Path(__file__).parent / ".models" / "m2m100"
EXTENDED = MODEL.with_name("madlad400")
_lock = threading.Lock()
_aliases = {"iw": "he", "jw": "jv", "zh-CN": "zh", "fr-CA": "fr", "pt-PT": "pt"}
_idle = None


def available():
    return any((path / "model.bin").is_file() for path in (MODEL, EXTENDED))


@lru_cache(maxsize=2)
def _languages(path):
    vocab = json.loads((path / "shared_vocabulary.json").read_text(encoding="utf8"))
    if path == EXTENDED:
        return {word[2:-1] for word in vocab if word.startswith("<2") and word.endswith(">")}
    return {word[2:-2] for word in vocab if word.startswith("__") and word.endswith("__")}


@lru_cache(maxsize=1)
def _load(path):
    import ctranslate2
    import sentencepiece
    engine = ctranslate2.Translator(str(path), compute_type="int8", intra_threads=4)
    filename = "spiece.model" if path == EXTENDED else "sentencepiece.bpe.model"
    return engine, sentencepiece.SentencePieceProcessor(model_file=str(path / filename))


def _release():
    with _lock:
        if threading.current_thread() is _idle:
            _load.cache_clear()


@lru_cache(maxsize=512)
def _detect(text):
    try:
        from langdetect import DetectorFactory, detect_langs
        from langdetect.lang_detect_exception import LangDetectException
    except ImportError:
        return None
    try:
        DetectorFactory.seed = 0
        best = detect_langs(text)[0]
        if best.prob >= .85:
            return {"zh-cn": "zh", "zh-tw": "zh"}.get(best.lang, best.lang)
    except (LangDetectException, IndexError):
        return None


def _source(text, source):
    text = text.strip().rstrip("'’")
    text = re.sub(r"(?i)^(?:hii+|he+y+|hell+o+)(?=\s|[!.?]|$)", "Hello", text)
    for script, code in [("[஀-௿]", "ta"), ("[ఀ-౿]", "te"), ("[ঀ-৿]", "bn"),
                         ("[਀-੿]", "pa"), ("[઀-૿]", "gu"), ("[ಀ-೿]", "kn"), ("[ഀ-ൿ]", "ml")]:
        if re.search(script, text):
            return text, code
    prepared, hint = prepare(text)
    if hint != "auto":
        return prepared, hint
    if re.search("[ऀ-ॿ]", text):
        return text, source if source in ("mr", "ne") else "hi"
    words = re.findall("[a-z]+", text.lower())
    if sum(ch.isalpha() for ch in text) >= 12:
        detected = _detect(text)
        if detected:
            return text, detected
    if words and (words[0] == "hello" or source in ("av", "hi", "hi-Latn", "ta", "te", "mr", "bn", "kn", "gu", "pa", "ml")):
        return text, "en"
    return text, source


@lru_cache(maxsize=512)
def _infer(text, source, target):
    global _idle
    base = _languages(MODEL) if (MODEL / "model.bin").is_file() else set()
    if source in base and target in base:
        path = MODEL
    elif (EXTENDED / "model.bin").is_file() and target in _languages(EXTENDED):
        path = EXTENDED
    else:
        return None
    engine, tokenizer = _load(path)
    if _idle:
        _idle.cancel()
    _idle = threading.Timer(120, _release)
    _idle.daemon = True
    _idle.start()
    extended = path == EXTENDED
    # MADLAD needs SentencePiece's leading word boundary before the target tag.
    tokens = tokenizer.encode(f"<2{target}> {text}" if extended else text, out_type=str)
    if len(tokens) > 480:
        return None
    inputs = [*tokens, "</s>"] if extended else [f"__{source}__", *tokens, "</s>"]
    result = engine.translate_batch([inputs], target_prefix=None if extended else [[f"__{target}__"]],
                                    beam_size=3 if extended else 4, max_decoding_length=min(512, 3*len(tokens)+16),
                                    no_repeat_ngram_size=3)[0]
    best = result.hypotheses[0]
    output = tokenizer.decode(best if extended else best[1:]).strip()
    if target == "av" and not re.search("[А-Яа-яЁёӀӏ]", output):
        return None
    if output.casefold() == text.casefold():
        return None
    return re.sub(r"\s+([?!.,])", r"\1", output) or None


def translate(text, source, target):
    if not available():
        return None
    with _lock:
        try:
            prepared, source = _source(text, _aliases.get(source, source))
            if target == "hi-Latn":
                if source == "hi" and not re.search("[ऀ-ॿ]", text):
                    return text
                hindi = prepared if source == "hi" else _infer(prepared, source, "hi")
                return romanize(hindi) if hindi else None
            target = _aliases.get(target, target)
            if source == target:
                return prepared if source == "hi" else text
            output = _infer(prepared, source, target)
            return output if output and matches_target(output, target) else None
        except (ImportError, RuntimeError, ValueError, OSError):
            return None
