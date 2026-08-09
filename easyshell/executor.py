from __future__ import annotations
import os
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any
from .schemas import ExecutionResult, PlannedAction

# Commands explicitly implemented. Everything else may be retrieved/matched but is never run.
READ_ONLY_EXTERNAL = {
    "IPCONFIG": ["ipconfig"],
    "NETSTAT": ["netstat"],
    "TASKLIST": ["tasklist"],
    "SYSTEMINFO": ["systeminfo"],
    "WHOAMI": ["whoami"],
}
NETWORK_WITH_TARGET = {
    "PING": "ping",
    "TRACERT": "tracert",
    "NSLOOKUP": "nslookup",
}

class ShellSession:
    def __init__(self):
        self.cwd = Path.cwd().resolve()

    def _resolve(self, value: str | None) -> Path:
        if not value:
            return self.cwd
        value = os.path.expandvars(os.path.expanduser(value.strip('"')))
        p = Path(value)
        if not p.is_absolute():
            p = self.cwd / p
        return p.resolve()

    def execute(self, action: PlannedAction, allow_mutations: bool = False) -> ExecutionResult:
        cmd = action.command.upper()
        args = action.arguments
        try:
            if cmd == "CD":
                target = self._resolve(str(args.get("path") or args.get("target") or ""))
                if not target.is_dir():
                    return ExecutionResult(ok=False, command=cmd, error=f"Not a directory: {target}")
                self.cwd = target
                return ExecutionResult(ok=True, command=cmd, output=str(self.cwd))

            if cmd == "DIR":
                target = self._resolve(str(args.get("path") or args.get("target") or "."))
                items = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
                out = "\n".join(("[DIR] " if p.is_dir() else "      ") + p.name for p in items)
                return ExecutionResult(ok=True, command=cmd, output=out or "(empty directory)")

            if cmd == "TREE":
                target = self._resolve(str(args.get("path") or args.get("target") or "."))
                lines: list[str] = []
                for root, dirs, files in os.walk(target):
                    rel = Path(root).relative_to(target)
                    depth = len(rel.parts)
                    if depth > 4:
                        dirs[:] = []
                        continue
                    lines.append("  " * depth + (Path(root).name if depth else str(target)))
                    for f in files[:50]:
                        lines.append("  " * (depth + 1) + f)
                return ExecutionResult(ok=True, command=cmd, output="\n".join(lines))

            if cmd == "TYPE":
                target = self._resolve(str(args.get("path") or args.get("file") or ""))
                if not target.is_file():
                    return ExecutionResult(ok=False, command=cmd, error=f"Not a file: {target}")
                if target.stat().st_size > 1_000_000:
                    return ExecutionResult(ok=False, command=cmd, error="Refusing to print files larger than 1 MB")
                return ExecutionResult(ok=True, command=cmd, output=target.read_text(encoding="utf-8", errors="replace"))

            if cmd == "WHERE":
                name = str(args.get("name") or args.get("file") or args.get("target") or "").strip()
                if not name:
                    return ExecutionResult(ok=False, command=cmd, error="A filename/program name is required")
                found = shutil.which(name)
                return ExecutionResult(ok=bool(found), command=cmd, output=found or "", error="Not found" if not found else "")

            if cmd in READ_ONLY_EXTERNAL:
                return self._run(READ_ONLY_EXTERNAL[cmd])

            if cmd in NETWORK_WITH_TARGET:
                target = str(args.get("host") or args.get("target") or "").strip()
                if not target:
                    return ExecutionResult(ok=False, command=cmd, error="A host/domain/IP is required")
                # Basic guard: no whitespace or shell metacharacters; subprocess is shell=False anyway.
                if any(ch.isspace() for ch in target) or any(ch in target for ch in ";&|><`$"):
                    return ExecutionResult(ok=False, command=cmd, error="Unsafe target value")
                return self._run([NETWORK_WITH_TARGET[cmd], target])

            if cmd == "MD":
                if not allow_mutations:
                    return ExecutionResult(ok=False, command=cmd, error="Mutating commands are disabled. Set EASYSHELL_ALLOW_MUTATIONS=true.")
                target = self._resolve(str(args.get("path") or args.get("name") or ""))
                target.mkdir(parents=True, exist_ok=False)
                return ExecutionResult(ok=True, command=cmd, output=f"Created {target}")

            return ExecutionResult(
                ok=False,
                command=cmd,
                error=f"{cmd} was matched by RAG but has no trusted executor yet. Add an explicit handler in executor.py."
            )
        except Exception as exc:
            return ExecutionResult(ok=False, command=cmd, error=str(exc))

    def _run(self, argv: list[str]) -> ExecutionResult:
        if os.name != "nt":
            return ExecutionResult(ok=False, command=argv[0].upper(), error="This executor targets Windows CMD and must run on Windows.")
        try:
            cp = subprocess.run(argv, cwd=self.cwd, capture_output=True, text=True, shell=False, timeout=30)
            return ExecutionResult(ok=cp.returncode == 0, command=argv[0].upper(), output=cp.stdout.strip(), error=cp.stderr.strip())
        except FileNotFoundError:
            return ExecutionResult(ok=False, command=argv[0].upper(), error=f"Executable not found: {argv[0]}")
