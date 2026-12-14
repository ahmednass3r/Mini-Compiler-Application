"""A reference interpreter that runs the syntax tree directly, used to check the compiled code."""

from minicompiler.ir import compute, format_num, to_value
from minicompiler.vm import RuntimeErr


def interpret(tree, inputs, max_steps=20000):
    env, output, queue, steps = {}, [], list(inputs), [0]

    def evaluate(node):
        if node.kind == "Number":
            return to_value(node.value)
        if node.kind == "Variable":
            if node.internal not in env:
                raise RuntimeErr("variable used before it has a value")
            return env[node.internal]
        if node.kind == "UnaryOp":
            value = evaluate(node.children[0])
            return -value if node.value == "-" else int(value == 0)
        left, right = evaluate(node.children[0]), evaluate(node.children[1])
        try:
            return compute(node.value, left, right)
        except ZeroDivisionError:
            raise RuntimeErr("division by zero")

    def execute(node):
        steps[0] += 1
        if steps[0] > max_steps:
            raise RuntimeErr("too many steps")
        kind = node.kind
        if kind in ("Program", "Block"):
            for child in node.children:
                execute(child)
        elif kind in ("Declare", "Assign"):
            if node.children:
                env[node.internal] = evaluate(node.children[0])
        elif kind == "Read":
            if not queue:
                raise RuntimeErr("no input")
            env[node.internal] = to_value(queue.pop(0))
        elif kind == "Print":
            parts = []
            for arg in node.children:
                if arg.kind == "String":
                    parts.append(arg.value[1:-1])
                elif arg.type == "float":
                    parts.append(format_num(float(evaluate(arg))))
                else:
                    parts.append(format_num(evaluate(arg)))
            output.append(" ".join(parts))
        elif kind == "If":
            if evaluate(node.children[0].children[0]):
                execute(node.children[1].children[0])
            elif len(node.children) == 3:
                execute(node.children[2].children[0])
        elif kind == "While":
            while evaluate(node.children[0].children[0]):
                execute(node.children[1].children[0])

    execute(tree)
    return output
