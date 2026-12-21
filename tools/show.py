"""show.py ID [ID ..]: speaker, Japanese and English of script lines, with two lines of context each side."""
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "script"

sys.stdout.reconfigure(encoding="utf-8")
for key in sys.argv[1:]:
    entries = json.loads((SCRIPT / f"{key.split(':')[0]}.json").read_text(encoding="utf-8"))["entries"]
    at = next((i for i, e in enumerate(entries) if e["id"] == key), None)
    if at is None:
        sys.exit(f"{key}: no such line")
    for i in range(max(0, at - 2), min(len(entries), at + 3)):
        e = entries[i]
        print(f"{'>>' if i == at else '  '} {e['id']} | {e.get('speaker', '')} | {e['jp']}\n      {e['en']}")
    print()
