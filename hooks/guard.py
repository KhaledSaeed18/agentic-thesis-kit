"""PreToolUse guard (Claude Code): keep the template and the snapshots read-only.

Denies, with a reason the agent sees:
 - Edit, Write, MultiEdit and NotebookEdit on any Word file (.docx, .dotx,
   .docm, .dotm): Word files change only through the kit's engine, which
   works through Word itself;
 - the same tools on anything in a workspace's report/template/ or
   report/versions/ folder, or in a folder of files the supervisor sent
   back, log/meetings/<record>/ (D38), or in a recorded run's folder,
   experiments/runs/<run>/ (D48);
 - shell commands that would delete, move, overwrite or unlock something in
   those folders (reading and copying from them is fine; a returned file is
   kept in log/meetings/<record>/ with the kit's `supervisor.py keep`, and a
   run is recorded, or excluded, only with `experiments.py`).

It reads the hook's JSON from stdin and needs only the standard library. It
is a second line of defence: the engine also checks the template's hash and
refuses to open protected files for editing, and the files are read-only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WORD_FILE = re.compile(r"\.(docx|dotx|docm|dotm)$", re.I)
PROTECTED = re.compile(r"report[\\/]+(template|versions)([\\/]|\b)|log[\\/]+meetings[\\/]+[^\\/\s\"']+[\\/]"
                       r"|experiments[\\/]+runs[\\/]+[^\\/\s\"']+[\\/]", re.I)
DESTROY = re.compile(
    r"(?<![\w-])(rm|del|erase|rmdir|rd|mv|move|ren|rename|Remove-Item|Move-Item|Rename-Item|Set-Content|"
    r"Add-Content|Out-File|Clear-Content|Clear-Item|attrib|icacls|chmod|takeown|Set-ItemProperty|truncate|"
    r"shred|unlink)(?![\w-])|sed\s+-i|\.IsReadOnly\s*=",
    re.I)
COPY = re.compile(r"(?<![\w-])(cp|copy|xcopy|robocopy|Copy-Item|rsync)(?![\w-])", re.I)
REDIRECT = re.compile(
    r">>?\s*[\"']?[^\s\"'|;&]*(report[\\/]+(template|versions)|log[\\/]+meetings[\\/]+[^\\/\s\"']+[\\/]"
    r"|experiments[\\/]+runs[\\/]+[^\\/\s\"']+[\\/])", re.I)


def deny(reason: str) -> int:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    return 0


def in_workspace_protected(path: str, cwd: str) -> bool:
    p = Path(path)
    if not p.is_absolute():
        p = Path(cwd or ".") / p
    p = Path(str(p).replace("\\", "/"))
    parts = [x.lower() for x in p.parts]
    for k in range(len(parts) - 1):
        if parts[k] == "report" and parts[k + 1] in ("template", "versions"):
            root = Path(*p.parts[:k])
            if (root / "thesis.yaml").exists():
                return True
        # a file inside log/meetings/<record>/ (not the record itself, log/meetings/<record>.md)
        # and a file inside a recorded run's folder, experiments/runs/<run>/
        if (parts[k], parts[k + 1]) in (("log", "meetings"), ("experiments", "runs")) and len(parts) > k + 3:
            root = Path(*p.parts[:k])
            if (root / "thesis.yaml").exists():
                return True
    return False


def check_command(cmd: str) -> str | None:
    for part in re.split(r"&&|\|\||;|\n|\|", cmd):
        if not PROTECTED.search(part):
            continue
        if REDIRECT.search(part):
            return "the command writes into report/template/, report/versions/, log/meetings/<record>/ or experiments/runs/<run>/"
        if DESTROY.search(part):
            return ("the command would change or unlock something in report/template/, report/versions/ or "
                    "log/meetings/<record>/")
        m = COPY.search(part)
        if m:
            args = [x for x in part[m.end():].split() if not x.startswith(("-", "/"))]
            if args and PROTECTED.search(args[-1]):
                return ("the command copies into report/template/, report/versions/, log/meetings/<record>/ or experiments/runs/<run>/ "
                        "(keep a returned file with supervisor.py keep)")
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    cwd = data.get("cwd", "")
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = ti.get("file_path") or ti.get("notebook_path") or ""
        if WORD_FILE.search(path):
            return deny(f"{Path(path).name} is a Word file. Word files change only through the thesis kit's "
                        "engine (it works through Word itself); never edit one as text.")
        if path and in_workspace_protected(path, cwd):
            return deny(f"{path} is in report/template/, report/versions/ or a folder of files the supervisor "
                        "sent back (log/meetings/<record>/), or a recorded run (experiments/runs/<run>/), which are "
                        "read-only. The template never changes, snapshots are made only by the kit's `snapshot` "
                        "command, a returned file is kept only with `supervisor.py keep`, and a run is recorded "
                        "or excluded only with `experiments.py`.")
    elif tool in ("Bash", "PowerShell"):
        why = check_command(ti.get("command") or "")
        if why:
            return deny(f"Blocked: {why}. The template copy and the snapshots are read-only; if one really "
                        "must change, the student does it by hand.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
