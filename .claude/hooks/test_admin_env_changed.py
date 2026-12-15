"""Tests for admin-env-changed.py. Run: python3 -m unittest discover -s .claude/hooks -v"""

import importlib.util
import io
import json
import pathlib
import unittest
from contextlib import redirect_stderr
from unittest import mock

_spec = importlib.util.spec_from_file_location(
    "admin_env_changed", pathlib.Path(__file__).with_name("admin-env-changed.py")
)
hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hook)

SECRET = "sup3r-secret-value"


def edit(path, old, new):
    return "Edit", {"file_path": path, "old_string": old, "new_string": new}


def write(path, content):
    return "Write", {"file_path": path, "content": content}


def bash(command):
    return "Bash", {"command": command}


class TriggersOnAdminCredentialChanges(unittest.TestCase):
    def assertTriggers(self, case):
        self.assertTrue(hook.touches_admin_env(*case), case)

    def test_edit_password(self):
        self.assertTriggers(edit("/p/backend/.env", "EMS_ADMIN_PASSWORD=a", f"EMS_ADMIN_PASSWORD={SECRET}"))

    def test_edit_email(self):
        self.assertTriggers(edit("backend/.env", "EMS_ADMIN_EMAIL=a@b.c", "EMS_ADMIN_EMAIL=d@e.f"))

    def test_edit_env_local(self):
        self.assertTriggers(edit("backend/.env.local", "x", "EMS_ADMIN_PASSWORD=y"))

    def test_write_with_admin_vars(self):
        self.assertTriggers(write("backend/.env", f"EMS_ADMIN_EMAIL=a@b.c\nEMS_ADMIN_PASSWORD={SECRET}\n"))

    def test_multiedit(self):
        self.assertTriggers(
            ("MultiEdit", {"file_path": "backend/.env", "edits": [{"old_string": "x", "new_string": "EMS_ADMIN_PASSWORD=y"}]})
        )

    def test_shell_redirects_into_env(self):
        self.assertTriggers(bash(f'printf "EMS_ADMIN_PASSWORD={SECRET}\\n" >> backend/.env'))
        self.assertTriggers(bash("echo EMS_ADMIN_EMAIL=a@b.c > backend/.env"))
        self.assertTriggers(bash("echo EMS_ADMIN_EMAIL=a@b.c>backend/.env"))

    def test_shell_tee_sed_mv(self):
        self.assertTriggers(bash("echo EMS_ADMIN_PASSWORD=x | tee -a backend/.env"))
        self.assertTriggers(bash("sed -i '' 's/EMS_ADMIN_PASSWORD=.*/EMS_ADMIN_PASSWORD=x/' backend/.env"))
        self.assertTriggers(bash("sed -i.bak s/EMS_ADMIN_EMAIL=a/EMS_ADMIN_EMAIL=b/ backend/.env"))
        self.assertTriggers(bash("cp /tmp/new-env-with-EMS_ADMIN_EMAIL backend/.env"))


class IgnoresEverythingElse(unittest.TestCase):
    def assertIgnored(self, case):
        self.assertFalse(hook.touches_admin_env(*case), case)

    def test_other_variables_in_env(self):
        self.assertIgnored(edit("backend/.env", "EMS_SEED_DATA=true", "EMS_SEED_DATA=false"))
        self.assertIgnored(write("backend/.env", "EMS_SEED_DATA=false\n"))

    def test_other_files_mentioning_the_variables(self):
        self.assertIgnored(edit("backend/README.md", "a", "EMS_ADMIN_PASSWORD=x"))
        self.assertIgnored(edit("backend/app/core/config.py", "admin_email", "EMS_ADMIN_EMAIL"))
        self.assertIgnored(write("backend/notes.txt", "EMS_ADMIN_PASSWORD=x"))

    def test_env_templates_are_not_credentials(self):
        self.assertIgnored(edit("backend/.env.example", "x", "EMS_ADMIN_PASSWORD=change-me"))
        self.assertIgnored(write("backend/.env.sample", "EMS_ADMIN_PASSWORD=change-me"))

    def test_similar_names(self):
        self.assertIgnored(edit("backend/.environment", "x", "EMS_ADMIN_PASSWORD=y"))
        self.assertIgnored(edit("backend/my.env.txt", "x", "EMS_ADMIN_PASSWORD=y"))

    def test_reading_is_not_changing(self):
        self.assertIgnored(bash("grep EMS_ADMIN backend/.env"))
        self.assertIgnored(bash("cat backend/.env | grep EMS_ADMIN_EMAIL"))
        self.assertIgnored(("Read", {"file_path": "backend/.env"}))

    def test_commands_that_merely_mention_things(self):
        # redirects elsewhere (2>&1, /dev/null) are not writes to .env
        self.assertIgnored(bash("python3 hook.py 2>&1 >/dev/null  # checks EMS_ADMIN_PASSWORD in .env"))
        self.assertIgnored(bash("echo EMS_ADMIN_PASSWORD=x > /tmp/out.txt"))
        self.assertIgnored(bash("cp backend/.env /tmp/backup && echo EMS_ADMIN_EMAIL"))  # .env is the source
        self.assertIgnored(bash("echo hello >> backend/.env"))  # writes .env but not the admin vars


class MainBehaviour(unittest.TestCase):
    def run_main(self, event):
        payload = event if isinstance(event, str) else json.dumps(event)
        stderr = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(payload)), mock.patch.object(hook, "notify") as notify, redirect_stderr(stderr):
            code = hook.main()
        return code, stderr.getvalue(), notify

    def test_exit_2_notifies_and_never_leaks_the_value(self):
        tool, tool_input = edit("backend/.env", "EMS_ADMIN_PASSWORD=a", f"EMS_ADMIN_PASSWORD={SECRET}")
        code, message, notify = self.run_main({"tool_name": tool, "tool_input": tool_input})
        self.assertEqual(code, 2)
        notify.assert_called_once()
        self.assertIn("restart", message.lower())
        self.assertNotIn(SECRET, message)

    def test_unrelated_event_is_silent(self):
        tool, tool_input = edit("src/app/app.ts", "a", "b")
        code, message, notify = self.run_main({"tool_name": tool, "tool_input": tool_input})
        self.assertEqual((code, message), (0, ""))
        notify.assert_not_called()

    def test_malformed_payload_never_breaks_the_session(self):
        for bad in ("not json", "", "[]", '{"tool_name": null, "tool_input": null}'):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_main(bad)[0], 0)


if __name__ == "__main__":
    unittest.main()
