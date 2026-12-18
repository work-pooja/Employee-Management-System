"""Tests for env-changed.py. Run: python3 -m unittest discover -s .claude/hooks -v"""

import importlib.util
import io
import json
import pathlib
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

_spec = importlib.util.spec_from_file_location(
    "env_changed", pathlib.Path(__file__).with_name("env-changed.py")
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


class ToolCallsThatChangeEnv(unittest.TestCase):
    def assertChanges(self, case):
        self.assertTrue(hook.tool_changes_env(*case)[0], case)

    def test_edit_any_variable(self):
        self.assertChanges(edit("/p/backend/.env", "EMS_SEED_DATA=true", "EMS_SEED_DATA=false"))
        self.assertChanges(edit("backend/.env", "x", "y"))  # no variable at all

    def test_edit_env_variants(self):
        self.assertChanges(edit("backend/.env.local", "x", "y"))
        self.assertChanges(edit(".env", "x", "y"))
        self.assertChanges(edit("backend/.env.production", "x", "y"))

    def test_write_and_multiedit(self):
        self.assertChanges(write("backend/.env", "A_B=1\n"))
        self.assertChanges(("MultiEdit", {"file_path": "backend/.env", "edits": [{"old_string": "a", "new_string": "b"}]}))

    def test_shell_writes(self):
        self.assertChanges(bash("echo EMS_X=1 >> backend/.env"))
        self.assertChanges(bash("echo hello>backend/.env"))
        self.assertChanges(bash("echo A=1 | tee -a backend/.env"))
        self.assertChanges(bash("sed -i '' 's/a/b/' backend/.env"))
        self.assertChanges(bash("sed -i.bak s/a/b/ backend/.env"))
        self.assertChanges(bash("cp /tmp/new backend/.env"))
        self.assertChanges(bash("mv backend/.env /tmp/old"))  # moving it away is a change
        self.assertChanges(bash("rm backend/.env"))
        self.assertChanges(bash("truncate -s 0 backend/.env"))

    def test_heredoc_that_writes_env_still_counts(self):
        self.assertChanges(bash("cat > backend/.env <<'EOF'\nEMS_ADMIN_PASSWORD=x\nEOF"))

    def test_reports_variable_names_never_values(self):
        _, path, names = hook.tool_changes_env(*edit("backend/.env", "EMS_ADMIN_PASSWORD=a", f"EMS_ADMIN_PASSWORD={SECRET}"))
        self.assertEqual(names, ["EMS_ADMIN_PASSWORD"])
        self.assertNotIn(SECRET, json.dumps([path, names]))


class ToolCallsThatDoNot(unittest.TestCase):
    def assertIgnored(self, case):
        self.assertFalse(hook.tool_changes_env(*case)[0], case)

    def test_other_files(self):
        self.assertIgnored(edit("backend/README.md", "a", "EMS_ADMIN_PASSWORD=x"))
        self.assertIgnored(edit("backend/app/core/config.py", "a", "b"))
        self.assertIgnored(write("backend/notes.txt", "EMS_ADMIN_PASSWORD=x"))

    def test_templates(self):
        self.assertIgnored(edit("backend/.env.example", "x", "EMS_ADMIN_PASSWORD=change-me"))
        self.assertIgnored(write("backend/.env.sample", "A=1"))
        self.assertIgnored(write("backend/.env.template", "A=1"))

    def test_similar_names(self):
        self.assertIgnored(edit("backend/.environment", "x", "y"))
        self.assertIgnored(edit("backend/my.env.txt", "x", "y"))
        self.assertIgnored(bash("echo x > backend/.environment"))

    def test_reading(self):
        self.assertIgnored(bash("grep EMS_ADMIN backend/.env"))
        self.assertIgnored(bash("cat backend/.env"))
        self.assertIgnored(bash("ls -la backend/.env"))
        self.assertIgnored(("Read", {"file_path": "backend/.env"}))

    def test_copying_from_env_is_a_read(self):
        self.assertIgnored(bash("cp backend/.env /tmp/backup"))
        self.assertIgnored(bash("cp backend/.env /tmp/backup && echo done"))

    def test_other_redirects_and_prose(self):
        self.assertIgnored(bash("python3 hook.py 2>&1 >/dev/null"))
        self.assertIgnored(bash("echo A=1 > /tmp/out.txt  # not the .env"))
        self.assertIgnored(bash("rm backend/.env.example"))

    def test_heredoc_text_that_only_describes_edits(self):
        message = "git commit -F - <<'EOF'\nhook runs when tee, sed -i, mv or rm touch .env\nEOF"
        self.assertIgnored(bash(message))
        pr = 'gh pr create --body "$(cat <<\'EOF\'\nThe script catches `echo A=1 >> backend/.env`\nEOF\n)"'
        self.assertIgnored(bash(pr))


class Dispatch(unittest.TestCase):
    def run_main(self, event):
        payload = event if isinstance(event, str) else json.dumps(event)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(payload)), \
                mock.patch.object(hook, "notify") as notify, \
                mock.patch.object(hook, "recently_alerted", return_value=False), \
                redirect_stdout(out), redirect_stderr(err):
            code = hook.main()
        return code, out.getvalue(), err.getvalue(), notify

    def test_tool_change_exit_2_notifies_and_never_leaks(self):
        tool, tool_input = edit("backend/.env", "EMS_ADMIN_PASSWORD=a", f"EMS_ADMIN_PASSWORD={SECRET}")
        code, out, err, notify = self.run_main({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": tool_input})
        self.assertEqual(code, 2)
        notify.assert_called_once()
        self.assertIn("EMS_ADMIN_PASSWORD", err)
        self.assertIn("ensure_admin", err)  # admin-specific note
        self.assertNotIn(SECRET, err + out)

    def test_non_admin_change_has_no_admin_note(self):
        tool, tool_input = edit("backend/.env", "EMS_SEED_DATA=true", "EMS_SEED_DATA=false")
        code, _, err, _ = self.run_main({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": tool_input})
        self.assertEqual(code, 2)
        self.assertNotIn("ensure_admin", err)

    def test_unrelated_tool_event_is_silent(self):
        tool, tool_input = edit("src/app/app.ts", "a", "b")
        code, out, err, notify = self.run_main({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": tool_input})
        self.assertEqual((code, out, err), (0, "", ""))
        notify.assert_not_called()

    def test_file_changed_warns_the_user(self):
        code, out, _, notify = self.run_main(
            {"hook_event_name": "FileChanged", "file_path": "/proj/backend/.env", "cwd": "/proj", "event": "change"}
        )
        self.assertEqual(code, 0)
        notify.assert_called_once()
        self.assertIn("backend/.env", json.loads(out)["systemMessage"])

    def test_file_changed_ignores_non_env_files_and_templates(self):
        for path in ("/proj/backend/README.md", "/proj/backend/.env.example"):
            with self.subTest(path=path):
                code, out, _, notify = self.run_main({"hook_event_name": "FileChanged", "file_path": path})
                self.assertEqual((code, out), (0, ""))
                notify.assert_not_called()

    def test_file_changed_wording_follows_the_event(self):
        for event, words in (("change", "was modified"), ("add", "was created"), ("unlink", "was deleted"), (None, "was modified")):
            with self.subTest(event=event):
                payload = {"hook_event_name": "FileChanged", "file_path": "/proj/backend/.env", "cwd": "/proj"}
                if event:
                    payload["event"] = event
                _, out, _, _ = self.run_main(payload)
                self.assertIn(words, json.loads(out)["systemMessage"])

    def test_debounce_key_is_the_absolute_path_not_the_display_label(self):
        keys = []
        with mock.patch.object(hook, "notify"), mock.patch.object(hook, "recently_alerted", side_effect=lambda k: keys.append(k) or False), redirect_stdout(io.StringIO()):
            for extra in ({"cwd": "/proj"}, {}):
                with mock.patch("sys.stdin", io.StringIO(json.dumps({"hook_event_name": "FileChanged", "file_path": "/proj/backend/.env", **extra}))):
                    hook.main()
        self.assertEqual(keys, ["/proj/backend/.env", "/proj/backend/.env"])

    def test_file_changed_without_a_path_still_alerts(self):
        code, _, _, notify = self.run_main({"hook_event_name": "FileChanged"})
        self.assertEqual(code, 0)
        notify.assert_called_once()

    def test_repeated_events_alert_once(self):
        with mock.patch.object(hook, "notify") as notify, \
                mock.patch.object(hook, "recently_alerted", side_effect=[False, True]), \
                mock.patch("sys.stdin", io.StringIO('{"hook_event_name":"FileChanged","file_path":"/p/.env"}')), \
                redirect_stdout(io.StringIO()):
            hook.main()
        with mock.patch.object(hook, "notify") as notify2, \
                mock.patch.object(hook, "recently_alerted", return_value=True), \
                mock.patch("sys.stdin", io.StringIO('{"hook_event_name":"FileChanged","file_path":"/p/.env"}')), \
                redirect_stdout(io.StringIO()) as out:
            hook.main()
        notify.assert_called_once()
        notify2.assert_not_called()
        self.assertEqual(out.getvalue(), "")

    def test_malformed_payloads_never_break_the_session(self):
        for bad in ("not json", "", "[]", '{"tool_name": null, "tool_input": null}', '{"hook_event_name": "FileChanged", "file_path": 5}'):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_main(bad)[0], 0)


class SessionStartWatchPaths(unittest.TestCase):
    def test_lists_existing_env_files_at_root_and_backend(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            (root / "backend").mkdir()
            for name in (".env", "backend/.env", "backend/.env.local", "backend/.env.example", "backend/app.py"):
                (root / name).write_text("A=1\n")
            out = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(json.dumps({"hook_event_name": "SessionStart", "cwd": str(root)}))), redirect_stdout(out):
                code = hook.main()
            paths = json.loads(out.getvalue())["hookSpecificOutput"]["watchPaths"]
        self.assertEqual(code, 0)
        self.assertEqual(sorted(pathlib.Path(p).name for p in paths), [".env", ".env", ".env.local"])
        self.assertTrue(all(pathlib.Path(p).is_absolute() for p in paths))

    def test_prints_nothing_when_there_are_no_env_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(json.dumps({"hook_event_name": "SessionStart", "cwd": tmp}))), redirect_stdout(out):
                hook.main()
        self.assertEqual(out.getvalue(), "")


class Debounce(unittest.TestCase):
    def test_second_alert_within_the_window_is_suppressed(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(hook.tempfile, "gettempdir", return_value=tmp):
            self.assertFalse(hook.recently_alerted("backend/.env"))
            self.assertTrue(hook.recently_alerted("backend/.env"))
            self.assertFalse(hook.recently_alerted(".env"))  # different file


if __name__ == "__main__":
    unittest.main()
