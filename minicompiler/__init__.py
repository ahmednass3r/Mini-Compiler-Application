"""Mini Compiler: a compiler for a small C-like language, with a GUI that shows every phase."""

from .compiler import compile_program
from .vm import RuntimeErr, run_program

__all__ = ["compile_program", "run_program", "RuntimeErr"]
__version__ = "1.0.0"
