"""Phase 5: optimization passes on the three-address code."""

from .ir import compute, defined_var, format_num, is_num, is_temp, replace_uses, to_value, use_counts


def fold(op, a, b):
    try:
        return format_num(compute(op, to_value(a), to_value(b)))
    except ZeroDivisionError:
        return None


def basic_blocks(code):
    blocks, current = [], []
    for ins in code:
        if ins[0] == "label" and current:
            blocks.append(current)
            current = []
        current.append(ins)
        if ins[0] in ("goto", "iffalse"):
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def per_block(code, func):
    out = []
    for block in basic_blocks(code):
        out.extend(func(block))
    return out


def constant_folding(code):
    def run(block):
        consts, out = {}, []
        for ins in block:
            ins = replace_uses(ins, consts)
            if ins[0] == "op" and is_num(ins[2]) and is_num(ins[4]):
                value = fold(ins[3], ins[2], ins[4])
                if value is not None:
                    ins = ("copy", ins[1], value)
            target = defined_var(ins)
            if target:
                consts.pop(target, None)
                if ins[0] == "copy" and is_num(ins[2]):
                    consts[target] = ins[2]
            out.append(ins)
        return out

    return per_block(code, run)


COMMUTATIVE = {"+", "*", "==", "!=", "&&", "||"}


def common_subexpression(code):
    def run(block):
        seen, alias, out = {}, {}, []
        for ins in block:
            ins = replace_uses(ins, alias)
            found = None
            if ins[0] == "op":
                a, op, b = ins[2], ins[3], ins[4]
                key = (op,) + tuple(sorted((a, b))) if op in COMMUTATIVE else (op, a, b)
                if key in seen:
                    found = seen[key]
                    ins = ("copy", ins[1], found)
            target = defined_var(ins)
            if target:
                seen = {k: v for k, v in seen.items() if target not in k[1:] and v != target}
                alias = {k: v for k, v in alias.items() if k != target and v != target}
                if found and is_temp(target):
                    alias[target] = found
                if ins[0] == "op" and target not in (ins[2], ins[4]):
                    a, op, b = ins[2], ins[3], ins[4]
                    key = (op,) + tuple(sorted((a, b))) if op in COMMUTATIVE else (op, a, b)
                    seen[key] = target
            out.append(ins)
        return out

    return per_block(code, run)


def copy_propagation(code):
    counts = use_counts(code)

    def run(block):
        merged, i = [], 0
        while i < len(block):
            ins = block[i]
            nxt = block[i + 1] if i + 1 < len(block) else None
            if (
                ins[0] == "op"
                and is_temp(ins[1])
                and nxt is not None
                and nxt[0] == "copy"
                and nxt[2] == ins[1]
                and counts.get(ins[1], 0) == 1
            ):
                merged.append(("op", nxt[1], ins[2], ins[3], ins[4]))
                i += 2
                continue
            merged.append(ins)
            i += 1
        copies, out = {}, []
        for ins in merged:
            ins = replace_uses(ins, copies)
            target = defined_var(ins)
            if target:
                copies = {k: v for k, v in copies.items() if k != target and v != target}
                if ins[0] == "copy" and is_temp(target) and not is_num(ins[2]) and ins[2] != target:
                    copies[target] = ins[2]
            out.append(ins)
        return out

    return per_block(code, run)


def dead_code_elimination(code):
    changed = True
    while changed:
        changed = False
        counts = use_counts(code)
        out = []
        for ins in code:
            target = defined_var(ins)
            if ins[0] in ("op", "copy") and counts.get(target, 0) == 0:
                changed = True
                continue
            if ins[0] == "copy" and ins[1] == ins[2]:
                changed = True
                continue
            if ins[0] == "iffalse" and is_num(ins[1]):
                changed = True
                if to_value(ins[1]) == 0:
                    out.append(("goto", ins[2]))
                continue
            out.append(ins)
        code, out = out, []
        reachable = True
        for ins in code:
            if ins[0] == "label":
                reachable = True
            if reachable:
                out.append(ins)
            else:
                changed = True
            if ins[0] == "goto":
                reachable = False
        code, out = out, []
        for i, ins in enumerate(code):
            if ins[0] == "goto" and i + 1 < len(code) and code[i + 1] == ("label", ins[1]):
                changed = True
                continue
            out.append(ins)
        code = out
        targets = {ins[-1] for ins in code if ins[0] in ("goto", "iffalse")}
        kept = [ins for ins in code if ins[0] != "label" or ins[1] in targets]
        if len(kept) != len(code):
            changed = True
        code = kept
    return code


OPTIMIZATION_PASSES = [
    ("Constant Folding + Propagation", constant_folding),
    ("Common Subexpression Elimination", common_subexpression),
    ("Copy Propagation", copy_propagation),
    ("Dead Code + Jump Elimination", dead_code_elimination),
]


def optimize(code):
    steps, current = [], code
    for name, func in OPTIMIZATION_PASSES:
        current = func(current)
        steps.append((name, current))
    return steps
