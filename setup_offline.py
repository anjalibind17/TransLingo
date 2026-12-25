"""Download pinned M2M100 model data once. No chat content is accessed."""
import hashlib
import sys
from pathlib import Path

import requests

REPO = "jncraton/m2m100_418M-ct2-int8"
REVISION = "7c1b2620a4e58dacecbd8bf89cfd6da7eb9eb7b0"
MODEL = Path(__file__).parent / ".models" / "m2m100"
if "--extended" in sys.argv:
    REPO = "Nextcloud-AI/madlad400-3b-mt-ct2-int8"
    REVISION = "aa32bbdeba7880eff2096ec044cb155a340a9400"
    MODEL = MODEL.with_name("madlad400")


def install():
    MODEL.mkdir(parents=True, exist_ok=True)
    info = requests.get(f"https://huggingface.co/api/models/{REPO}/revision/{REVISION}?blobs=true", timeout=30)
    info.raise_for_status()
    metadata = {item["rfilename"]: item for item in info.json()["siblings"]}
    tokenizer = "spiece.model" if MODEL.name == "madlad400" else "sentencepiece.bpe.model"
    for name in ["config.json", "shared_vocabulary.json", tokenizer, "model.bin"]:
        path = MODEL / name
        meta = metadata[name]
        if path.exists() and path.stat().st_size == meta["size"]:
            continue
        print("Installing", name, flush=True)
        pending = path.with_suffix(".part")
        digest = hashlib.sha256()
        with requests.get(f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}",
                          timeout=90, stream=True) as response:
            response.raise_for_status()
            with pending.open("wb") as out:
                for chunk in response.iter_content(1024 * 1024):
                    digest.update(chunk)
                    out.write(chunk)
        if pending.stat().st_size != meta["size"] or ("lfs" in meta and digest.hexdigest() != meta["lfs"]["sha256"]):
            raise ValueError(f"Invalid download for {name}")
        pending.replace(path)


if __name__ == "__main__":
    install()
