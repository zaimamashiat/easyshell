from __future__ import annotations
import json
import re
from pathlib import Path
from .schemas import CommandRecord

CATEGORY_HINTS = {
    "filesystem": {"CD","DIR","COPY","XCOPY","ROBOCOPY","MOVE","REN","DEL","ERASE","RD","MD","TREE","TYPE","WHERE","ATTRIB","COMP","FC","FIND","FINDSTR","OPENFILES","TOUCH","MKLINK"},
    "network": {"ARP","IPCONFIG","NET","NETSH","NETSTAT","NBTSTAT","NSLOOKUP","PING","PATHPING","TRACERT","ROUTE","PORTQRY","FTP","RASDIAL","RASPHONE"},
    "process": {"TASKLIST","TASKKILL","KILL","PSKILL","PSLIST","PSSUSPEND","START"},
    "system": {"SYSTEMINFO","VER","VOL","WHOAMI","DATE","TIME","NOW","MEM","MSINFO","POWERCFG","CHKDSK","CHKNTFS","SFC","SHUTDOWN"},
    "security": {"CACLS","ICACLS","XCACLS","CIPHER","PERMS","NTRIGHTS","RUNAS","CMDKEY"},
    "services": {"SC","NETSVC","PSSERVICE","SCLIST"},
}

HIGH_RISK = {"DEL","ERASE","DELTREE","RD","FORMAT","SHUTDOWN","TASKKILL","KILL","PSKILL","DISKPART","REG","REGEDIT","REGINI","SFC","BCDBOOT","BOOTCFG","NTRIGHTS","RUNAS","SC"}
MEDIUM_RISK = {"COPY","XCOPY","ROBOCOPY","MOVE","REN","MD","MKLINK","ATTRIB","SET","SETX","POWERCFG","NETSH","ROUTE"}

EXAMPLES = {
    "CD": ["go to Downloads", "change to the parent folder", "take me to this directory"],
    "DIR": ["show files here", "what is in this folder", "list this directory"],
    "IPCONFIG": ["what is my IP address", "show my network adapter configuration"],
    "NETSTAT": ["show active network connections", "what ports are open"],
    "PING": ["can I reach google.com", "test connectivity to this server"],
    "TRACERT": ["trace the route to a host", "how does traffic reach this server"],
    "NSLOOKUP": ["look up the IP for this domain", "query DNS"],
    "TASKLIST": ["show running programs", "list processes"],
    "TASKKILL": ["stop process 1234", "kill this process"],
    "WHOAMI": ["who am I", "what user am I logged in as"],
    "SYSTEMINFO": ["tell me about this computer", "show system information"],
    "WHERE": ["find this executable", "locate this file in the path"],
    "TYPE": ["show this text file", "read this file in the terminal"],
    "TREE": ["show the folder tree", "display directory structure"],
    "MD": ["create a folder called reports", "make a new directory"],
    "COPY": ["copy this file to Documents", "duplicate this file"],
    "MOVE": ["move this file to Downloads", "relocate this file"],
    "REN": ["rename this file", "change the filename"],
    "DEL": ["delete this file", "remove this file permanently"],
}

def _category(name: str) -> str:
    up = name.upper()
    for cat, names in CATEGORY_HINTS.items():
        if up in names:
            return cat
    return "other"

def _risk(name: str) -> str:
    up = name.upper()
    if up in HIGH_RISK:
        return "high"
    if up in MEDIUM_RISK:
        return "medium"
    return "low"

def parse_reference(text_path: Path) -> list[CommandRecord]:
    lines = text_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    records: list[CommandRecord] = []
    current: CommandRecord | None = None
    # Commands in the source mostly begin with indentation + a command token.
    pattern = re.compile(r"^\s{3,}((?:FOR /F|FOR|[A-Za-z][A-Za-z0-9/]*|::))\s+(.+?)\s*$", re.IGNORECASE)
    for raw in lines:
        line = raw.rstrip()
        m = pattern.match(line)
        if m:
            name, desc = m.group(1), m.group(2).replace("•", "").strip()
            current = CommandRecord(
                name=name.upper(),
                description=desc,
                category=_category(name),
                risk=_risk(name),
                examples=EXAMPLES.get(name.upper(), []),
            )
            records.append(current)
        elif current and line.strip() and not re.fullmatch(r"[a-z]", line.strip()):
            # Continuation line from wrapped PDF text.
            if not re.match(r"^An A-Z Index", line):
                current.description = (current.description + " " + line.strip()).strip()
    # Keep first occurrence of each command name.
    unique: dict[str, CommandRecord] = {}
    for r in records:
        unique.setdefault(r.name, r)
    return list(unique.values())

def load_catalog(data_dir: Path) -> list[CommandRecord]:
    json_path = data_dir / "commands.json"
    if json_path.exists():
        return [CommandRecord.model_validate(x) for x in json.loads(json_path.read_text(encoding="utf-8"))]
    txt_path = data_dir / "easyshell_commands.txt"
    records = parse_reference(txt_path)
    json_path.write_text(json.dumps([r.model_dump() for r in records], indent=2), encoding="utf-8")
    return records
