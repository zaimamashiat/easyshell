from pathlib import Path
from easyshell.catalog import parse_reference

def test_expected_commands_present():
    root = Path(__file__).resolve().parents[1]
    records = parse_reference(root / "data" / "easyshell_commands.txt")
    names = {r.name for r in records}
    for expected in {"CD", "DIR", "IPCONFIG", "NETSTAT", "PING", "TASKLIST", "WHOAMI"}:
        assert expected in names
