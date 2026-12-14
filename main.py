"""Start Mini Compiler: `python main.py` opens the GUI, `python main.py file.mc` runs a program."""

import sys

from minicompiler.cli import main

if __name__ == "__main__":
    sys.exit(main())
