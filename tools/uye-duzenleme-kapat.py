"""Freeze current authenticated unpublishes before disabling selection."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from uye_archive import read_selection

data = root / "data"
archive = json.loads((data / "uye-arsivi.json").read_text(encoding="utf-8"))
active, generation, hidden = read_selection(data, archive)
if active:
    settings = dict(enabled=False, generation=generation, hidden=sorted(hidden))
    (data / "uye-duzenleme.json").write_text(json.dumps(settings, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"Yayından kaldırma seçimi kapalı; kaldırılmış {len(hidden)} kayıt korunuyor.")
