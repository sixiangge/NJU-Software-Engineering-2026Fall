"""Regression tests for interactive account commands."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from secondhand.application import Application
from secondhand.cli import Client, parser
from secondhand.database import Database
from secondhand.domain import BusinessError


class PasswordPromptTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.app = Application(Database(Path(self.directory.name) / "test.db"))
        self.client = Client(self.app)

    def test_account_creation_reprompts_for_invalid_password(self):
        for command, name in (("bootstrap", "admin"), ("register", "seller")):
            with (
                self.subTest(command=command),
                patch(
                    "secondhand.cli.getpass.getpass", side_effect=["short", "Testing123"]
                ) as read,
                redirect_stdout(io.StringIO()) as output,
            ):
                result = self.client.execute(parser().parse_args([command, name]))
                self.assertGreater(result["id"], 0)
                self.assertEqual(read.call_count, 2)
                self.assertIn("8～64", output.getvalue())

    def test_login_reprompts_after_wrong_password(self):
        self.app.bootstrap("admin", "Testing123")
        with (
            patch("secondhand.cli.getpass.getpass", side_effect=["short", "Testing123"]) as read,
            redirect_stdout(io.StringIO()),
        ):
            result = self.client.execute(parser().parse_args(["login", "admin"]))
        self.assertEqual(result["username"], "admin")
        self.assertEqual(read.call_count, 2)

    def test_login_stops_after_five_failures_and_preserves_lockout(self):
        self.app.bootstrap("admin", "Testing123")
        with (
            patch("secondhand.cli.getpass.getpass", return_value="incorrect") as read,
            redirect_stdout(io.StringIO()),
            self.assertRaises(BusinessError),
        ):
            self.client.execute(parser().parse_args(["login", "admin"]))
        self.assertEqual(read.call_count, 5)
        with self.assertRaises(BusinessError):
            self.app.login("admin", "Testing123")
