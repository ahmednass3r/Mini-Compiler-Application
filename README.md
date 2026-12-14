# Mini Compiler

I built this for my compilers course. The goal was to make a compiler where you can actually *see* what each phase does, instead of just getting a result at the end. You write a small C-like program, and the GUI shows you the tokens, the syntax tree, the symbol table, the intermediate code, what the optimizer changed, the final assembly, and then it runs the program.

It's written in Python and only uses the standard library (Tkinter for the GUI), so there's nothing to install.

![Mini Compiler running the prime numbers example](docs/screenshots/run.png)

## What the language looks like

I kept the language small but tried to make it big enough to write real programs, like loops, conditions and nested blocks. Here's a factorial:

```c
int n;
read(n);
int fact = 1;
int i = 1;
while (i <= n) {
    fact = fact * i;
    i = i + 1;
}
print("Factorial of", n, "is", fact);
```

It supports `int` and `float`, `if` / `else`, `while`, `{ }` blocks with their own scope, the usual math and comparison operators, `&&` `||` `!`, `read()` for input and `print()` for output. There are more examples in the [`examples`](examples) folder.

## How it works

The compiler goes through the phases you'd see in any compiler textbook:

1. **Lexical analysis** splits the code into tokens using regular expressions.
2. **Syntax analysis** is a recursive descent parser (one function per grammar rule) that builds the syntax tree.
3. **Semantic analysis** builds the symbol table and checks things like undeclared variables, assigning a float to an int, and scopes. If you declare `x` inside a block when there's already an `x` outside, the inner one gets renamed to `x_2` so they don't get mixed up later.
4. **Intermediate code** turns the tree into three-address code. Loops and ifs become labels and jumps.
5. **Optimization** does constant folding, common subexpression elimination, copy propagation and dead code elimination. On the demo program it takes the code from 18 instructions down to 6.
6. **Code generation** turns it into assembly for a simple machine with one register.
7. **Run**: I wrote a small virtual machine that executes that assembly, so you can see the program actually work.

The optimization tab was my favourite part. It shows each pass before and after, with removed lines in red and new ones in green:

![Optimization tab](docs/screenshots/optimization.png)

## Running it

You need Python 3.9 or newer.

```bash
git clone https://github.com/ahmednass3r/Mini-Compiler-Application.git
cd Mini-Compiler-Application

python main.py
```

Pick one of the examples from the list, then either press **Next Step** to go through the phases one at a time, or **Run** to do everything at once. If the program uses `read()`, put the input values in the box above the buttons.

You can also run programs from the terminal without the GUI:

```bash
python main.py examples/factorial.mc --input 5
```

and add `--show tac`, `--show optimized` or `--show asm` to print the code from those phases too.

(On Linux you might need to install Tkinter first: `sudo apt install python3-tk`.)

## A few more screenshots

This is the syntax tree for the even/odd example. After semantic analysis, each node also shows its type:

![Syntax tab](docs/screenshots/syntax_tree.png)

And this is the factorial program as three-address code. You can see how the while loop turned into labels and jumps:

![Intermediate code tab](docs/screenshots/intermediate_code.png)

If there's an error, compilation stops at that phase and the line gets highlighted in the editor:

![Semantic errors](docs/screenshots/semantic_errors.png)

## Testing

The hardest part to get right was the optimizer. It's easy to write an optimization that looks fine but quietly breaks a program once loops are involved. So besides normal tests for the examples and error cases, I wrote a test that generates 400 random programs and runs each one three ways: through a simple interpreter that walks the syntax tree, as unoptimized assembly, and as optimized assembly. If the outputs don't all match, something is wrong.

```bash
python -m unittest -v
```

## Project layout

```text
main.py                 starts the GUI (or the command line if you pass a file)
minicompiler/
    lexer.py            phase 1
    parser.py           phase 2
    semantic.py         phase 3
    ir.py               phase 4
    optimizer.py        phase 5
    codegen.py          phase 6
    vm.py               phase 7
    gui.py              the Tkinter window
    cli.py              command line
examples/               sample programs
tests/                  tests + the reference interpreter
```

## What I'd add next

Functions with parameters, arrays, and a code generator that uses more than one register.

---

Made by **Ahmed Nasser**. MIT licensed, see [LICENSE](LICENSE).
