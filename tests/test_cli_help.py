"""Exercise CLI help without calling any command or opening a picture."""

import re
import subprocess
import sys
import unittest

from localpix import __main__ as cli


class CommandHelpTests(unittest.TestCase):
    def help(self, *args):
        result = subprocess.run(
            [sys.executable, "-m", "localpix", *args],
            capture_output=True, check=True,
        )
        self.assertEqual(result.stderr, b"")
        text = result.stdout.decode("ascii")
        self.assertNotIn("\x1b", text)
        return text

    def test_each_command_lists_its_own_arguments(self):
        arguments = {
            "report": "PICTURE",
            "read": "PICTURE",
            "boxes": "PICTURE",
            "cover": "PICTURE OUT",
            "strip": "PICTURE OUT",
            "crop": "PICTURE OUT L,T,R,B",
            "pdf": "OUT.pdf PICTURE [PICTURE ...]",
            "kinds": "",
            "doctor": "",
            "tools": "[mcp|openai|anthropic]",
            "call": "TOOL [JSON]",
        }
        for command, expected in arguments.items():
            with self.subTest(command=command):
                text = self.help(command, "--help")
                self.assertEqual(text.splitlines()[0], f"Usage: localpix {command} {expected}".rstrip())
                self.assertEqual(text, self.help(command, "-h"))

    def test_relevant_options_and_defaults(self):
        self.assertIn("--pages PAGES", self.help("boxes", "--help"))
        self.assertIn("--covered", self.help("read", "--help"))
        self.assertIn("--box L,T,R,B", self.help("cover", "--help"))
        self.assertNotIn("--box", self.help("crop", "--help"))
        self.assertIn("Default: mcp.", self.help("tools", "--help"))
        self.assertIn("Default arguments: {}.", self.help("call", "--help"))

    def test_root_help_still_lists_commands(self):
        self.assertIn("Command line:", self.help("--help"))
        self.assertIn("doctor", self.help("--help"))


def choices_from_error(stderr):
    """Return the choices named in an argparse invalid-choice error, or None.

    Python releases differ on whether they quote each choice: some print
    (choose from 'report', 'read'), others (choose from report, read).
    """
    match = re.search(rb"invalid choice: .*\(choose from ([^)]*)\)", stderr)
    if match is None:
        return None
    return [c.strip().strip("'\"") for c in match.group(1).decode("ascii").split(",")]


class ChoicesFromErrorTests(unittest.TestCase):
    def test_quoted_and_unquoted_choices_read_the_same(self):
        for stderr in (
            b"error: argument command: invalid choice: 'x' (choose from 'report', 'read')\n",
            b"error: argument command: invalid choice: 'x' (choose from report, read)\n",
        ):
            with self.subTest(stderr=stderr):
                self.assertEqual(choices_from_error(stderr), ["report", "read"])

    def test_other_errors_give_none(self):
        self.assertIsNone(choices_from_error(b"error: unrecognized arguments: --x\n"))


class CommandChoicesTests(unittest.TestCase):
    def parser_choices(self):
        """Return the commands the parser accepts, read from its invalid-choice error."""
        result = subprocess.run(
            [sys.executable, "-m", "localpix", "not-a-command"],
            capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        choices = choices_from_error(result.stderr)
        self.assertIsNotNone(choices, result.stderr)
        return choices

    def test_parser_choices_come_from_command_help(self):
        self.assertEqual(self.parser_choices(), list(cli._COMMAND_HELP))

    def test_every_accepted_command_has_help(self):
        choices = self.parser_choices()
        self.assertTrue(choices)
        for command in choices:
            with self.subTest(command=command):
                result = subprocess.run(
                    [sys.executable, "-m", "localpix", command, "--help"],
                    capture_output=True, check=True,
                )
                self.assertEqual(
                    result.stdout.decode("ascii").splitlines()[0].split()[:3],
                    ["Usage:", "localpix", command],
                )
