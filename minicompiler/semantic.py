"""Phase 3: semantic analysis. Symbol table, scopes and type checking."""

from .ir import is_temp


class Symbol:
    def __init__(self, name, var_type, scope, line, internal):
        self.name = name
        self.type = var_type
        self.scope = scope
        self.line = line
        self.internal = internal
        self.used = False
        self.assigned = False


def semantic_analysis(tree):
    scopes, symbols, errors, warnings = [{}], [], [], []
    taken = set()

    def lookup(name):
        for scope in reversed(scopes):
            if name in scope:
                return scope[name]
        return None

    def check(node):
        if node.kind == "Number":
            return node.type
        if node.kind == "Variable":
            sym = lookup(node.value)
            if sym is None:
                errors.append(f"Line {node.line}: variable '{node.value}' is not declared")
                node.type = "error"
                return node.type
            sym.used = True
            if not sym.assigned:
                warnings.append(
                    f"Line {node.line}: variable '{node.value}' may be used before it gets a value"
                )
                sym.assigned = True
            node.internal, node.type = sym.internal, sym.type
            return node.type
        if node.kind == "UnaryOp":
            t = check(node.children[0])
            node.type = t if node.value == "-" or t == "error" else "int"
            return node.type
        left, right = (check(c) for c in node.children)
        if "error" in (left, right):
            node.type = "error"
        elif node.value == "%" and "float" in (left, right):
            errors.append(f"Line {node.line}: operator '%' needs int operands")
            node.type = "error"
        elif node.value in ("+", "-", "*", "/"):
            node.type = "float" if "float" in (left, right) else "int"
        else:
            node.type = "int"
        if (
            node.value in ("/", "%")
            and node.children[1].kind == "Number"
            and float(node.children[1].value) == 0
        ):
            warnings.append(f"Line {node.line}: division by zero")
        return node.type

    def assign(name, sym, value_type, line):
        if value_type == "float" and sym.type == "int":
            errors.append(f"Line {line}: type mismatch, cannot assign float to int '{name}'")
        elif value_type == "int" and sym.type == "float":
            warnings.append(f"Line {line}: int value converted to float for '{name}'")
        sym.assigned = True

    def visit(node):
        if node.kind == "Declare":
            value_type = check(node.children[0]) if node.children else None
            if node.name in scopes[-1]:
                errors.append(f"Line {node.line}: variable '{node.name}' is already declared in this scope")
                return
            base = f"{node.name}_v" if is_temp(node.name) or node.name == "R0" else node.name
            internal, n = base, 1
            while internal in taken and lookup(node.name) is not None:
                n += 1
                internal = f"{base}_{n}"
            taken.add(internal)
            sym = Symbol(node.name, node.var_type, len(scopes) - 1, node.line, internal)
            scopes[-1][node.name] = sym
            symbols.append(sym)
            node.internal = internal
            if value_type and value_type != "error":
                assign(node.name, sym, value_type, node.line)
        elif node.kind == "Assign":
            value_type = check(node.children[0])
            sym = lookup(node.value)
            if sym is None:
                errors.append(f"Line {node.line}: variable '{node.value}' is not declared")
            else:
                node.internal = sym.internal
                if value_type != "error":
                    assign(node.value, sym, value_type, node.line)
        elif node.kind == "Read":
            sym = lookup(node.value)
            if sym is None:
                errors.append(f"Line {node.line}: variable '{node.value}' is not declared")
            else:
                node.internal, node.type = sym.internal, sym.type
                sym.assigned = True
        elif node.kind == "Print":
            for arg in node.children:
                if arg.kind == "String":
                    arg.type = "string"
                else:
                    check(arg)
        elif node.kind == "Block":
            scopes.append({})
            for child in node.children:
                visit(child)
            scopes.pop()
        elif node.kind in ("If", "While"):
            for part in node.children:
                if part.kind == "Condition":
                    check(part.children[0])
                else:
                    visit(part.children[0])
        else:
            for child in node.children:
                visit(child)

    visit(tree)
    for sym in symbols:
        if not sym.used:
            warnings.append(f"Line {sym.line}: variable '{sym.name}' is declared but never used")
    return symbols, errors, warnings
