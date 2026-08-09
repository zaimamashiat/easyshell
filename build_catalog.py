from pathlib import Path
import json
from easyshell.catalog import parse_reference

root = Path(__file__).resolve().parent
records = parse_reference(root / "data" / "easyshell_commands.txt")
out = root / "data" / "commands.json"
out.write_text(json.dumps([r.model_dump() for r in records], indent=2), encoding="utf-8")
print(f"Wrote {len(records)} commands to {out}")
