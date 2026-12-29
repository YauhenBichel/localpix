"""Command line:  python3 -m localpix <command>

{commands}

PICTURE can also be a PDF: each page is read as a picture; --pages 1-3,5 takes some pages.

Everything runs on this machine. No network call is made.
"""
import argparse
import sys

from . import reader
from .commands import COMMANDS, box

# Keep the original name for callers that list the available commands.
_COMMAND_HELP = COMMANDS


def _print_command_help(command):
    print("Usage: localpix " + command.usage)
    print()
    print(command.description)
    if command.options:
        print()
        print("Options: " + command.options)
    print("Use localpix --help for the full command list.")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if len(argv) == 2 and argv[0] in COMMANDS and argv[1] in ("-h", "--help"):
        _print_command_help(COMMANDS[argv[0]])
        return 0
    commands = "\n".join("  " + cmd.overview() for cmd in COMMANDS.values())
    p = argparse.ArgumentParser(prog="localpix", description=__doc__ and __doc__.format(commands=commands),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=list(COMMANDS))
    p.add_argument("args", nargs="*")
    p.add_argument("--kind", action="append", default=[], help="private value kind to find or cover (see 'kinds'; repeatable)")
    p.add_argument("--word", action="append", default=[], help="text to find or cover, any case (repeatable)")
    p.add_argument("--regex", action="append", default=[], help="regular expression to find or cover (repeatable)")
    p.add_argument("--box", action="append", default=[], type=box, help="box L,T,R,B in pixels to cover (repeatable)")
    p.add_argument("--lang", action="append", default=[], help="reader language, e.g. en-US (Vision) or eng (Tesseract) (repeatable)")
    p.add_argument("--covered", action="store_true", help="replace private values with [kind] in 'read' output")
    p.add_argument("--pages", default=None, help="for a PDF: pages like 1-3,5 (default all)")
    args = p.parse_args(argv)
    command = COMMANDS[args.command]
    if len(args.args) < command.min_args:
        p.error("%s needs %d argument(s); run 'localpix --help' for usage" % (command.name, command.min_args))
    try:
        return command.run(args, args.args)
    except argparse.ArgumentError as e:
        p.error(str(e))
    except (reader.NoReader, ValueError, OSError, RuntimeError) as e:
        print("localpix: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
