"""Command-line interface: compile and run a .mc file without the GUI."""

import argparse
import sys

from .compiler import compile_program
from .ir import tac_text
from .vm import RuntimeErr, VirtualMachine


def report_errors(result):
    phase = result["failed_at"]
    if phase == 0:
        print("Lexical errors:")
        messages = result["lex_errors"]
    elif phase == 1:
        print("Syntax error:")
        messages = [result["syntax_error"]]
    else:
        print("Semantic errors:")
        messages = result["sem_errors"]
    for message in messages:
        print("  " + message)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="minicompiler",
        description="Compile and run a Mini Compiler program. Run with no file to open the GUI.",
    )
    parser.add_argument("file", nargs="?", help="source file (.mc). Leave out to open the GUI.")
    parser.add_argument("-i", "--input", default="", help='values for read(), e.g. "4 10 20"')
    parser.add_argument(
        "-s",
        "--show",
        action="append",
        choices=["tokens", "tac", "optimized", "asm", "warnings"],
        default=[],
        help="also print a phase's result (can be repeated)",
    )
    args = parser.parse_args(argv)

    if args.file is None:
        from .gui import main as gui_main

        gui_main()
        return 0

    with open(args.file, encoding="utf-8") as f:
        result = compile_program(f.read())
    if result["failed_at"] is not None:
        report_errors(result)
        return 1

    if "tokens" in args.show:
        print("== Tokens")
        for kind, lexeme, line, col in result["tokens"][:-1]:
            print(f"  {line}:{col:<4} {kind:<10} {lexeme}")
    if "warnings" in args.show:
        print("== Warnings")
        for warning in result["sem_warnings"] or ["none"]:
            print("  " + warning)
    if "tac" in args.show:
        print("== Three-address code")
        print(tac_text(result["tac"]))
    if "optimized" in args.show:
        print("== Optimized code")
        print(tac_text(result["optimized"]))
    if "asm" in args.show:
        print("== Assembly")
        print("\n".join(result["asm"]))
    if args.show:
        print("== Output")

    queue = args.input.replace(",", " ").split()

    def ask_input():
        if queue:
            return queue.pop(0)
        try:
            return input("read> ")
        except EOFError:
            return None

    vm = VirtualMachine(result["asm"], ask_input)
    try:
        vm.run()
    except RuntimeErr as e:
        for line in vm.output:
            print(line)
        print(f"Runtime error: {e}")
        return 1
    for line in vm.output:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
