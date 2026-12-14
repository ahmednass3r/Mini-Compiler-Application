import random
import unittest

from minicompiler import RuntimeErr, compile_program, run_program
from minicompiler.codegen import code_generation
from minicompiler.examples import EXAMPLES
from minicompiler.ir import count_instr

from .reference import interpret


def run(source, inputs=""):
    result = compile_program(source)
    assert result["failed_at"] is None, result
    return run_program(result["asm"], inputs.split()).output


class ExampleProgramsTest(unittest.TestCase):
    def test_factorial(self):
        self.assertEqual(run(EXAMPLES["Factorial (while loop)"][0], "5"), ["Factorial of 5 is 120"])

    def test_even_odd(self):
        source = EXAMPLES["Even or odd (if-else)"][0]
        self.assertEqual(run(source, "7"), ["7 is odd"])
        self.assertEqual(run(source, "10"), ["10 is even"])

    def test_average(self):
        source = EXAMPLES["Sum and average (float)"][0]
        self.assertEqual(run(source, "4 10 20 30 45"), ["Sum = 105.0", "Average = 26.25"])

    def test_primes(self):
        output = run(EXAMPLES["Prime numbers (nested loops)"][0], "20")
        self.assertEqual([int(line.split()[0]) for line in output], [2, 3, 5, 7, 11, 13, 17, 19])

    def test_scopes(self):
        self.assertEqual(run(EXAMPLES["Scopes (blocks)"][0]), ["inner x = 5", "outer x = 10"])

    def test_optimization_demo(self):
        result = compile_program(EXAMPLES["Optimization demo"][0])
        self.assertEqual(count_instr(result["tac"]), 18)
        self.assertEqual(count_instr(result["optimized"]), 6)
        self.assertEqual(run_program(result["asm"], ["2"]).output, ["c = 30 d = 40"])


class ErrorTest(unittest.TestCase):
    def test_lexical_error(self):
        result = compile_program(EXAMPLES["Error: lexical"][0])
        self.assertEqual(result["failed_at"], 0)
        self.assertIn("invalid character '@'", result["lex_errors"][0])

    def test_syntax_error(self):
        result = compile_program(EXAMPLES["Error: syntax"][0])
        self.assertEqual(result["failed_at"], 1)
        self.assertIn("expected ')'", result["syntax_error"])

    def test_semantic_errors(self):
        result = compile_program(EXAMPLES["Error: semantic"][0])
        self.assertEqual(result["failed_at"], 2)
        errors = " ".join(result["sem_errors"])
        self.assertIn("already declared", errors)
        self.assertIn("cannot assign float to int", errors)
        self.assertIn("'k' is not declared", errors)

    def test_runtime_division_by_zero(self):
        result = compile_program("int x = 0; print(5 / x);")
        with self.assertRaises(RuntimeErr):
            run_program(result["asm"], [])

    def test_operator_precedence(self):
        self.assertEqual(run("print(2 + 3 * 4, (2 + 3) * 4, 7 / 2, 7 % 3, -7 / 2);"), ["14 20 3 1 -3"])


VARIABLES = ["a", "b", "c", "n", "i"]


def random_expr(depth=0):
    r = random.random()
    if depth > 2 or r < 0.3:
        return random.choice([str(random.randint(0, 9)), random.choice(VARIABLES)])
    if r < 0.4:
        return "-" + random_expr(depth + 1)
    if r < 0.45:
        return "!" + random_expr(depth + 1)
    if r < 0.55:
        return f"({random_expr(depth + 1)} * {random.randint(0, 3)})"
    op = random.choice(["+", "-", "+", "/", "%", "<", ">=", "==", "!=", "&&", "||"])
    return f"({random_expr(depth + 1)} {op} {random_expr(depth + 1)})"


def random_statement(depth=0):
    r = random.random()
    if depth > 1 or r < 0.45:
        return f"{random.choice(VARIABLES[:4])} = {random_expr()};"
    if r < 0.6:
        return f'print({random_expr()}, "x", {random.choice(VARIABLES)});'
    if r < 0.8:
        text = f"if ({random_expr()}) {{ {random_statement(depth + 1)} {random_statement(depth + 1)} }}"
        if random.random() < 0.5:
            text += f" else {{ {random_statement(depth + 1)} }}"
        return text
    return f"i = 0; while (i < {random.randint(0, 4)}) {{ {random_statement(depth + 1)} i = i + 1; }}"


def random_program():
    lines = ["int a = 1; int b = 2; int c = 3; int n; read(n); int i = 0;"]
    lines += [random_statement() for _ in range(random.randint(3, 8))]
    lines.append("print(a, b, c, n, i);")
    return "\n".join(lines)


class RandomProgramTest(unittest.TestCase):
    """The optimized and unoptimized code must print the same as the reference interpreter."""

    def test_random_programs(self):
        random.seed(2026)
        checked = 0
        for _ in range(400):
            source = random_program()
            inputs = [str(random.randint(-5, 9))]
            result = compile_program(source)
            self.assertIsNone(result["failed_at"], source)
            try:
                expected = interpret(result["tree"], inputs)
            except RuntimeErr:
                continue
            unoptimized = run_program(code_generation(result["tac"]), inputs).output
            optimized = run_program(result["asm"], inputs).output
            self.assertEqual(unoptimized, expected, source)
            self.assertEqual(optimized, expected, source)
            checked += 1
        self.assertGreater(checked, 150)


if __name__ == "__main__":
    unittest.main()
