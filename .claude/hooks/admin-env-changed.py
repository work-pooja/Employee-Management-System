#!/usr/bin/env python3
"""PostToolUse hook: react when the admin credentials in a .env file are changed.

Fires after Claude edits/writes a `.env*` file (or runs a shell command that writes one)
and the change involves EMS_ADMIN_EMAIL or EMS_ADMIN_PASSWORD. It then:
  1. shows a macOS notification (if osascript exists), and
  2. exits with code 2 so the message on stderr is fed back to Claude, which tells the user.

It never prints the values themselves, only that the variables were touched.
Limits: it only sees changes made through Claude's tools. Edits you make by hand in the
IDE or a terminal do not trigger it.
"""

import json
import re
import shutil
import subprocess
import sys

ADMIN_VARS = re.compile(r"EMS_ADMIN_(EMAIL|PASSWORD)")
# .env, .env.local, ... but not committed templates such as .env.example.
ENV_NAME = r"\.env(?:\.(?!(?:example|sample|template)\b)[\w.-]+)?"
ENV_FILE = re.compile(rf"(^|/){ENV_NAME}$")
# A shell command that WRITES to a .env file: redirect into it, tee, sed -i, mv/cp.
# Merely mentioning or reading it (grep, cat, 2>&1) does not count.
SHELL_WRITES_ENV = re.compile(
    rf">>?\s*[^\s;|&]*{ENV_NAME}(?![\w.-])"
    rf"|\btee\b[^;|&\n]*{ENV_NAME}(?![\w.-])"
    rf"|\bsed\s+-\w*i\w*\b[^;|&\n]*{ENV_NAME}(?![\w.-])"
    # mv/cp only count when .env is the destination (the last argument).
    rf"|\b(?:mv|cp)\b[^;|&\n]*\s['\"]?(?:[^\s;|&'\"]*/)?{ENV_NAME}['\"]?\s*(?:$|[;|&])"
)

MESSAGE = (
    "Admin credentials (EMS_ADMIN_EMAIL / EMS_ADMIN_PASSWORD) in a .env file were changed.\n"
    "- The backend reads .env only at startup: restart it for the change to apply.\n"
    "- ensure_admin() only CREATES the admin when that email does not exist yet. Changing the "
    "password of an existing admin, or switching the email, does not update the stored user "
    "(a new email creates a second admin; the old one stays).\n"
    "- .env is git-ignored. Never commit it or paste its values into chat, code or PRs.\n"
    "Tell the user about this."
)


def touches_admin_env(tool: str, tool_input: dict) -> bool:
    if tool in ("Edit", "Write", "MultiEdit"):
        if not ENV_FILE.search(str(tool_input.get("file_path", ""))):
            return False
        text = " ".join(
            [str(tool_input.get(key, "")) for key in ("old_string", "new_string", "content")]
            + [json.dumps(tool_input.get("edits", []))]
        )
        return bool(ADMIN_VARS.search(text))
    if tool == "Bash":
        command = str(tool_input.get("command", ""))
        return bool(ADMIN_VARS.search(command) and SHELL_WRITES_ENV.search(command))
    return False


def notify() -> None:
    if not shutil.which("osascript"):
        return
    try:
        subprocess.run(
            [
                "osascript",
                "-e",
                'display notification "Admin credentials in .env changed. Restart the backend." '
                'with title "Employee Management System"',
            ],
            check=False,
            timeout=5,
            capture_output=True,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # never break a session because of a malformed hook payload
    if not isinstance(event, dict):
        return 0
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if not touches_admin_env(str(event.get("tool_name") or ""), tool_input):
        return 0
    notify()
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
