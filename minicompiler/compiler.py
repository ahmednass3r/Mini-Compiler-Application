"""Runs all compiler phases on a program and collects their results."""

from .codegen import code_generation
from .ir import TACGenerator
from .lexer import lexical_analysis
from .optimizer import optimize
from .parser import CompileError, Parser
from .semantic import semantic_analysis


def compile_program(code):
    result = {"failed_at": None}
    tokens, lex_errors = lexical_analysis(code)
    result["tokens"], result["lex_errors"] = tokens, lex_errors
    if lex_errors:
        result["failed_at"] = 0
        return result
    try:
        result["tree"] = Parser(tokens).parse()
    except CompileError as e:
        result["syntax_error"] = str(e)
        result["failed_at"] = 1
        return result
    symbols, errors, warnings = semantic_analysis(result["tree"])
    result["symbols"], result["sem_errors"], result["sem_warnings"] = symbols, errors, warnings
    if errors:
        result["failed_at"] = 2
        return result
    result["tac"] = TACGenerator().generate(result["tree"])
    result["opt_steps"] = optimize(result["tac"])
    result["optimized"] = result["opt_steps"][-1][1]
    result["asm"] = code_generation(result["optimized"])
    return result
