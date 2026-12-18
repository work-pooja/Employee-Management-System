#!/usr/bin/env python3
"""Alert when a `.env` file is modified.

One script, three hook events (see .claude/settings.json):

* PostToolUse  - Claude changed a `.env*` file with Edit/Write/MultiEdit, or ran a shell command
                 that writes, moves or deletes one. Shows a macOS notification and exits 2 so a
                 reminder is fed back to Claude, which tells you.
* FileChanged  - a `.env*` file changed on disk, no matter who changed it (you in the IDE, a
                 terminal, another tool). Shows a macOS notification and a warning in the UI.
* SessionStart - tells Claude Code which absolute `.env*` paths to watch for FileChanged
                 (the matcher alone only covers the project root).

Only variable NAMES are ever reported, never values. Templates (.env.example/.sample/.template)
and other files are ignored, and a malformed payload never breaks a session.

Limits: FileChanged needs a Claude Code session to be running, and a file that does not exist
when the session starts is only watched at the project root.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# .env, .env.local, ... but not committed templates such as .env.example.
ENV_NAME = r"\.env(?:\.(?!(?:example|sample|template)\b)[\w.-]+)?"
ENV_FILE = re.compile(rf"(^|/){ENV_NAME}$")
VAR_NAME = re.compile(r"\b([A-Z][A-Z0-9_]{2,})=")
ADMIN_VARS = {"EMS_ADMIN_EMAIL", "EMS_ADMIN_PASSWORD"}

END = r"(?![\w.-])"
# A shell command that changes a .env file: redirect into it, tee, sed -i, mv, rm, truncate,
# or cp with .env as the destination. Reading it (cat, grep) or mentioning it does not count.
SHELL_WRITES_ENV = re.compile(
    rf">>?\s*[^\s;|&]*{ENV_NAME}{END}"
    rf"|\btee\b[^;|&\n]*{ENV_NAME}{END}"
    rf"|\bsed\s+-\w*i\w*\b[^;|&\n]*{ENV_NAME}{END}"
    rf"|\b(?:mv|rm|unlink|truncate)\b[^;|&\n]*{ENV_NAME}{END}"
    # cp only counts when .env is the destination (the last argument).
    rf"|\bcp\b[^;|&\n]*\s['\"]?(?:[^\s;|&'\"]*/)?{ENV_NAME}['\"]?\s*(?:$|[;|&])"
)
# Heredoc bodies are data (commit messages, PR text), not commands: drop them before matching.
HEREDOC = re.compile(r"(<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n).*?\n[ \t]*\2[ \t]*(?=\n|$)", re.S)

DEBOUNCE_SECONDS = 2.0


def variable_names(text: str) -> list[str]:
    return sorted(set(VAR_NAME.findall(text)))


def tool_changes_env(tool: str, tool_input: dict) -> tuple[bool, str, list[str]]:
    """Return (changed, file label, variable names) for a Claude tool call."""
    if tool in ("Edit", "Write", "MultiEdit"):
        path = str(tool_input.get("file_path", ""))
        if not ENV_FILE.search(path):
            return False, "", []
        text = " ".join(
            [str(tool_input.get(key, "")) for key in ("old_string", "new_string", "content")]
            + [json.dumps(tool_input.get("edits", []))]
        )
        return True, path, variable_names(text)
    if tool == "Bash":
        command = str(tool_input.get("command", ""))
        if SHELL_WRITES_ENV.search(HEREDOC.sub(r"\1", command)):
            return True, ".env", variable_names(command)
    return False, "", []


def label(path: str, project_dir: str) -> str:
    try:
        return os.path.relpath(path, project_dir) if project_dir and os.path.isabs(path) else path
    except ValueError:
        return path


def notify(text: str) -> None:
    if not shutil.which("osascript"):
        return
    safe = text.replace("\\", " ").replace('"', "'")
    try:
        subprocess.run(
            [
                "osascript",
                "-e",
                f'display notification "{safe}" with title "Employee Management System"',
            ],
            check=False,
            timeout=5,
            capture_output=True,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def recently_alerted(key: str) -> bool:
    """One save can raise several file events; alert once per burst."""
    state = Path(tempfile.gettempdir()) / "ems-env-alert.json"
    now = time.time()
    try:
        data = json.loads(state.read_text())
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    if now - float(data.get(key, 0) or 0) < DEBOUNCE_SECONDS:
        return True
    data[key] = now
    try:
        state.write_text(json.dumps(data))
    except OSError:
        pass
    return False


def handle_tool(event: dict) -> int:
    tool_input = event.get("tool_input")
    changed, path, names = tool_changes_env(
        str(event.get("tool_name") or ""), tool_input if isinstance(tool_input, dict) else {}
    )
    if not changed:
        return 0
    where = label(path, str(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR", "")))
    shown = ", ".join(names) if names else "unknown"
    notify(f"{where} was modified by Claude. Restart the backend to apply it.")
    lines = [
        f"A .env file was modified through Claude's tools: {where} (variables seen: {shown}).",
        "Values are not shown here and must not be pasted anywhere.",
        "- The backend reads .env only at startup: restart it for the change to apply.",
        "- .env is git-ignored. Never commit it or put its values in code, chat or PRs.",
    ]
    if ADMIN_VARS & set(names):
        lines.append(
            "- Admin credentials were touched: ensure_admin() only CREATES the admin when that "
            "email does not exist yet. A new password for an existing admin is ignored, and a "
            "new email creates a second admin."
        )
    lines.append("Tell the user about this change.")
    print("\n".join(lines), file=sys.stderr)
    return 2


def handle_file_changed(event: dict) -> int:
    path = str(event.get("file_path") or event.get("path") or "")
    name = os.path.basename(path)
    if path and not ENV_FILE.search(name):
        return 0
    project_dir = str(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR", ""))
    where = label(path, project_dir) or ".env"
    action = {"add": "was created", "unlink": "was deleted"}.get(
        str(event.get("event") or ""), "was modified"
    )
    if recently_alerted(os.path.abspath(path) if path else ".env"):
        return 0
    text = f"{where} {action}. If you did not do this, check the file. Restart the backend to apply."
    notify(text)
    print(json.dumps({"systemMessage": f"WARNING: {text}"}))
    return 0


def handle_session_start(event: dict) -> int:
    project_dir = Path(str(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR", "") or "."))
    paths = []
    for folder in (project_dir, project_dir / "backend"):
        try:
            for entry in sorted(folder.iterdir()):
                if entry.is_file() and ENV_FILE.search(entry.name):
                    paths.append(str(entry.resolve()))
        except OSError:
            continue
    if paths:
        print(
            json.dumps(
                {"hookSpecificOutput": {"hookEventName": "SessionStart", "watchPaths": paths}}
            )
        )
    return 0


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # never break a session because of a malformed hook payload
    if not isinstance(event, dict):
        return 0
    name = event.get("hook_event_name")
    if name == "FileChanged":
        return handle_file_changed(event)
    if name == "SessionStart":
        return handle_session_start(event)
    return handle_tool(event)


if __name__ == "__main__":
    sys.exit(main())
