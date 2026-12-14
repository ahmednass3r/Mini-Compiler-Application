"""Phase 7: a small virtual machine that runs the generated assembly."""

from .codegen import OPCODES
from .ir import compute, format_num, to_value


class RuntimeErr(Exception):
    pass


class VirtualMachine:
    def __init__(self, asm, ask_input, max_steps=200000):
        self.program, self.labels = [], {}
        for line in asm:
            if line.endswith(":"):
                self.labels[line[:-1]] = len(self.program)
            else:
                parts = line.split(None, 1)
                args = parts[1] if len(parts) > 1 else ""
                if parts[0] != "OUTS":
                    args = [a.strip() for a in args.split(",")] if args else []
                self.program.append((parts[0], args))
        self.ask_input = ask_input
        self.max_steps = max_steps
        self.memory, self.output, self.line_parts = {}, [], []
        self.steps, self.r0 = 0, 0

    def value(self, x):
        if x.startswith("#"):
            return to_value(x[1:])
        if x == "R0":
            return self.r0
        if x not in self.memory:
            raise RuntimeErr(f"variable '{x}' is used before it has a value")
        return self.memory[x]

    def run(self):
        pc = 0
        while True:
            if self.steps >= self.max_steps:
                raise RuntimeErr(f"stopped after {self.max_steps} instructions (infinite loop?)")
            op, args = self.program[pc]
            self.steps += 1
            pc += 1
            if op == "HALT":
                if self.line_parts:
                    self.output.append(" ".join(self.line_parts))
                return
            if op == "MOV":
                if args[0] == "R0":
                    self.r0 = self.value(args[1])
                else:
                    self.memory[args[0]] = self.r0
            elif op in OPCODES.values():
                sym = [k for k, v in OPCODES.items() if v == op][0]
                try:
                    self.r0 = compute(sym, self.r0, self.value(args[1]))
                except ZeroDivisionError:
                    raise RuntimeErr("division by zero")
            elif op == "JMP":
                pc = self.labels[args[0]]
            elif op == "JZ":
                if self.r0 == 0:
                    pc = self.labels[args[1]]
            elif op == "IN":
                text = self.ask_input()
                if text is None:
                    raise RuntimeErr("no input value was given for read()")
                try:
                    self.r0 = to_value(text.strip())
                except ValueError:
                    raise RuntimeErr(f"invalid input value '{text}'")
            elif op == "OUT":
                self.line_parts.append(format_num(self.r0))
            elif op == "OUTF":
                self.line_parts.append(format_num(float(self.r0)))
            elif op == "OUTS":
                self.line_parts.append(args[1:-1])
            elif op == "OUTLN":
                self.output.append(" ".join(self.line_parts))
                self.line_parts = []


def run_program(asm, inputs):
    queue = list(inputs)
    vm = VirtualMachine(asm, lambda: queue.pop(0) if queue else None)
    vm.run()
    return vm
