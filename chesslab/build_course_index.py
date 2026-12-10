"""Generate the small catalogue ID index from published corpora, not the tables/caches."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))
def index():
    kpk = load("v02/positions.json")
    manifest = load("kpkp/manifest.json")
    kpkp = [r for f in manifest["files"] for r in load("kpkp/" + f)]
    assert len(kpkp) == manifest["count"]
    result = {"kpk": [r["id"] for r in kpk], "kpkp": [r["id"] for r in kpkp]}
    for ids in result.values():
        assert len(ids) == len(set(ids))
    return result
if __name__ == "__main__":
    (ROOT / "course-index.json").write_text(json.dumps(index(), indent=2) + "\n", encoding="utf-8")
