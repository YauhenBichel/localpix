"""The parser, help and dispatch should all follow the command registry."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch

from localpix import __main__ as cli
from localpix.commands import COMMANDS, Command


class CommandTests(unittest.TestCase):
    def test_every_command_has_usage_help_and_a_handler(self):
        self.assertTrue(COMMANDS)
        for name, command in COMMANDS.items():
            with self.subTest(name=name):
                self.assertEqual(command.name, name)
                self.assertTrue(command.usage.strip())
                self.assertTrue(command.description.strip())
                self.assertIn(name, command.overview())
                self.assertGreaterEqual(command.min_args, 0)
                if command.min_args:
                    self.assertTrue(command.arguments.strip())
                self.assertTrue(callable(command.run))

    def test_registering_a_command_supplies_help_checks_and_dispatch(self):
        run = Mock(return_value=7)
        command = Command("sample", "INPUT", "Try a sample.", "--word TEXT", 1, run)
        with patch.dict(COMMANDS, {command.name: command}):
            with redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as help_exit:
                cli.main(["--help"])
            self.assertEqual(help_exit.exception.code, 0)
            self.assertIn("sample INPUT", out.getvalue())

            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.main(["sample", "--help"]), 0)
            self.assertIn("Usage: localpix sample INPUT", out.getvalue())
            self.assertIn("Try a sample.", out.getvalue())
            self.assertIn("Options: --word TEXT", out.getvalue())

            with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as error:
                cli.main(["sample"])
            self.assertEqual(error.exception.code, 2)
            self.assertIn("sample needs 1 argument(s)", err.getvalue())
            run.assert_not_called()

            self.assertEqual(cli.main(["sample", "input.png", "--word", "sample"]), 7)
            run.assert_called_once()
            args, rest = run.call_args.args
            self.assertEqual(args.word, ["sample"])
            self.assertEqual(rest, ["input.png"])

    def test_cover_warns_when_a_value_or_text_layer_remains(self):
        for result, warning in [
            ({"left": 1, "by_page": [{"page": 2, "left": 1}]}, "PDF, page(s) 2"),
            ({"left": 0, "text_layer": True}, "still has a text layer"),
        ]:
            with self.subTest(result=result), patch("localpix.edit.cover", return_value=result):
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(cli.main(["cover", "in.pdf", "out.pdf", "--kind", "all"]), 1)
                self.assertIn(warning, err.getvalue())
