"""Restore the six pinned public source files; fail if a live file has changed."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    sources = json.loads((ROOT / "data/manifests/budget_location_sources.json").read_text())
    for source in sources:
        target = ROOT / source["path"]
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == source["sha256"]:
            print("verified", source["path"])
            continue
        with urlopen(source["url"], timeout=60) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != source["sha256"]:
            raise ValueError(f"Source changed; review a new vintage before replacing {target.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        print("restored", source["path"])


if __name__ == "__main__":
    main()
