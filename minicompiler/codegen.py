"""Phase 6: code generation. Translates three-address code into assembly for a one-register machine."""

from .ir import is_num, is_temp, use_counts

OPCODES = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "%": "MOD",
    "<": "LT",
    "<=": "LE",
    ">": "GT",
    ">=": "GE",
    "==": "EQ",
    "!=": "NE",
    "&&": "AND",
    "||": "OR",
}


def first_load(ins):
    if ins is None:
        return None
    if ins[0] in ("op", "copy"):
        return ins[2]
    if ins[0] == "iffalse":
        return ins[1]
    return None


def code_generation(code):
    asm, in_reg = [], set()
    operand = lambda x: f"#{x}" if is_num(x) else x
    counts = use_counts(code)

    def load(x):
        nonlocal in_reg
        if x not in in_reg:
            asm.append(f"MOV   R0, {operand(x)}")
            in_reg = {x}

    for idx, ins in enumerate(code):
        k = ins[0]
        nxt = code[idx + 1] if idx + 1 < len(code) else None
        if k == "label":
            asm.append(f"{ins[1]}:")
            in_reg = set()
        elif k == "goto":
            asm.append(f"JMP   {ins[1]}")
            in_reg = set()
        elif k == "iffalse":
            load(ins[1])
            asm.append(f"JZ    R0, {ins[2]}")
        elif k == "read":
            asm += ["IN    R0", f"MOV   {ins[1]}, R0"]
            in_reg = {ins[1]}
        elif k == "print":
            for kind, v in ins[1]:
                if kind == "str":
                    asm.append(f"OUTS  {v}")
                else:
                    load(v)
                    asm.append("OUTF  R0" if kind == "float" else "OUT   R0")
            asm.append("OUTLN")
        else:
            load(ins[2])
            if k == "op":
                asm.append(f"{OPCODES[ins[3]]:<5} R0, {operand(ins[4])}")
                in_reg = set()
            if not (is_temp(ins[1]) and counts.get(ins[1], 0) == 1 and first_load(nxt) == ins[1]):
                asm.append(f"MOV   {ins[1]}, R0")
            in_reg.add(ins[1])
    asm.append("HALT")
    return asm
