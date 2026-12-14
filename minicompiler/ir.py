"""Phase 4: intermediate code (three-address code), plus helpers shared by the later phases."""

import math
import re


def is_num(x):
    return isinstance(x, str) and re.fullmatch(r"-?\d+(\.\d+)?", x) is not None


def is_temp(x):
    return isinstance(x, str) and re.fullmatch(r"t\d+", x) is not None


def to_value(x):
    return float(x) if "." in x else int(x)


def format_num(v):
    if isinstance(v, float):
        text = f"{v:.6f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    return str(v)


def compute(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b == 0:
            raise ZeroDivisionError
        return int(a / b) if isinstance(a, int) and isinstance(b, int) else a / b
    if op == "%":
        if b == 0:
            raise ZeroDivisionError
        return int(math.fmod(a, b))
    if op == "<":
        return int(a < b)
    if op == "<=":
        return int(a <= b)
    if op == ">":
        return int(a > b)
    if op == ">=":
        return int(a >= b)
    if op == "==":
        return int(a == b)
    if op == "!=":
        return int(a != b)
    if op == "&&":
        return int(bool(a) and bool(b))
    return int(bool(a) or bool(b))


class TACGenerator:
    def __init__(self):
        self.code = []
        self.temps = 0
        self.labels = 0

    def new_temp(self):
        self.temps += 1
        return f"t{self.temps}"

    def new_label(self):
        self.labels += 1
        return f"L{self.labels}"

    def expr(self, node):
        if node.kind == "Number":
            return node.value
        if node.kind == "Variable":
            return node.internal
        if node.kind == "UnaryOp":
            value = self.expr(node.children[0])
            temp = self.new_temp()
            if node.value == "-":
                self.code.append(("op", temp, "0", "-", value))
            else:
                self.code.append(("op", temp, value, "==", "0"))
            return temp
        left = self.expr(node.children[0])
        right = self.expr(node.children[1])
        temp = self.new_temp()
        self.code.append(("op", temp, left, node.value, right))
        return temp

    def stmt(self, node):
        kind = node.kind
        if kind in ("Program", "Block"):
            for child in node.children:
                self.stmt(child)
        elif kind in ("Declare", "Assign"):
            if node.children:
                self.code.append(("copy", node.internal, self.expr(node.children[0])))
        elif kind == "Read":
            self.code.append(("read", node.internal))
        elif kind == "Print":
            args = []
            for arg in node.children:
                if arg.kind == "String":
                    args.append(("str", arg.value))
                else:
                    args.append(("float" if arg.type == "float" else "int", self.expr(arg)))
            self.code.append(("print", args))
        elif kind == "If":
            cond = self.expr(node.children[0].children[0])
            else_label, end_label = self.new_label(), None
            self.code.append(("iffalse", cond, else_label))
            self.stmt(node.children[1].children[0])
            if len(node.children) == 3:
                end_label = self.new_label()
                self.code.append(("goto", end_label))
            self.code.append(("label", else_label))
            if end_label:
                self.stmt(node.children[2].children[0])
                self.code.append(("label", end_label))
        elif kind == "While":
            start, end = self.new_label(), self.new_label()
            self.code.append(("label", start))
            cond = self.expr(node.children[0].children[0])
            self.code.append(("iffalse", cond, end))
            self.stmt(node.children[1].children[0])
            self.code.append(("goto", start))
            self.code.append(("label", end))

    def generate(self, tree):
        self.stmt(tree)
        return self.code


def print_args_text(args):
    return ", ".join(v if k == "str" else v for k, v in args)


def instr_text(ins):
    kind = ins[0]
    if kind == "op":
        return f"{ins[1]} = {ins[2]} {ins[3]} {ins[4]}"
    if kind == "copy":
        return f"{ins[1]} = {ins[2]}"
    if kind == "label":
        return f"{ins[1]}:"
    if kind == "goto":
        return f"goto {ins[1]}"
    if kind == "iffalse":
        return f"ifFalse {ins[1]} goto {ins[2]}"
    if kind == "read":
        return f"read {ins[1]}"
    return f"print {print_args_text(ins[1])}"


def tac_lines(code):
    lines, n = [], 0
    for ins in code:
        if ins[0] == "label":
            lines.append(f"     {instr_text(ins)}")
        else:
            n += 1
            lines.append(f"{n:>3}:    {instr_text(ins)}")
    return lines


def tac_text(code):
    return "\n".join(tac_lines(code))


def count_instr(code):
    return sum(1 for ins in code if ins[0] != "label")


def quadruples(code):
    rows = []
    for ins in code:
        k = ins[0]
        if k == "op":
            rows.append((ins[3], ins[2], ins[4], ins[1]))
        elif k == "copy":
            rows.append(("=", ins[2], "", ins[1]))
        elif k == "label":
            rows.append(("label", "", "", ins[1]))
        elif k == "goto":
            rows.append(("goto", "", "", ins[1]))
        elif k == "iffalse":
            rows.append(("ifFalse", ins[1], "", ins[2]))
        elif k == "read":
            rows.append(("read", "", "", ins[1]))
        else:
            for kind, v in ins[1]:
                rows.append(("print", v, "", ""))
    return rows


def defined_var(ins):
    if ins[0] in ("op", "copy"):
        return ins[1]
    if ins[0] == "read":
        return ins[1]
    return None


def used_vars(ins):
    k = ins[0]
    if k == "op":
        vals = [ins[2], ins[4]]
    elif k == "copy":
        vals = [ins[2]]
    elif k == "iffalse":
        vals = [ins[1]]
    elif k == "print":
        vals = [v for kind, v in ins[1] if kind != "str"]
    else:
        vals = []
    return [v for v in vals if not is_num(v)]


def replace_uses(ins, mapping):
    get = lambda v: mapping.get(v, v)
    k = ins[0]
    if k == "op":
        return ("op", ins[1], get(ins[2]), ins[3], get(ins[4]))
    if k == "copy":
        return ("copy", ins[1], get(ins[2]))
    if k == "iffalse":
        return ("iffalse", get(ins[1]), ins[2])
    if k == "print":
        return ("print", [(kind, v if kind == "str" else get(v)) for kind, v in ins[1]])
    return ins


def use_counts(code):
    counts = {}
    for ins in code:
        for v in used_vars(ins):
            counts[v] = counts.get(v, 0) + 1
    return counts
