"""Phase 2: syntax analysis. A recursive descent parser that builds the syntax tree."""


class CompileError(Exception):
    pass


class Node:
    def __init__(self, kind, value=None, children=None, line=0):
        self.kind = kind
        self.value = value
        self.children = children or []
        self.line = line
        self.type = None

    def label(self, with_type=False):
        text = self.kind if self.value is None else f"{self.kind}: {self.value}"
        return f"{text}   [{self.type}]" if with_type and self.type else text


TOKEN_NAMES = {
    "RP": "')'",
    "LP": "'('",
    "SEMI": "';'",
    "ASSIGN": "'='",
    "ID": "identifier",
    "LBRACE": "'{'",
    "RBRACE": "'}'",
    "COMMA": "','",
}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def at(self, kind, value=None):
        tok = self.peek()
        return tok[0] == kind and (value is None or tok[1] == value)

    def match(self, kind, value=None):
        tok = self.peek()
        if tok[0] == kind and (value is None or tok[1] == value):
            self.pos += 1
            return tok
        expected = f"'{value}'" if value else TOKEN_NAMES.get(kind, kind)
        found = tok[1] or "end of file"
        raise CompileError(f"Line {tok[2]}: expected {expected} but found '{found}'")

    def parse(self):
        statements = []
        while not self.at("EOF"):
            statements.append(self.statement())
        return Node("Program", children=statements)

    def statement(self):
        kind, value, line, _ = self.peek()
        if kind == "KEYWORD" and value in ("int", "float"):
            return self.declaration()
        if kind == "KEYWORD" and value == "read":
            self.match("KEYWORD")
            self.match("LP")
            name = self.match("ID")[1]
            self.match("RP")
            self.match("SEMI")
            return Node("Read", name, line=line)
        if kind == "KEYWORD" and value == "print":
            self.match("KEYWORD")
            self.match("LP")
            args = [self.print_arg()]
            while self.at("COMMA"):
                self.match("COMMA")
                args.append(self.print_arg())
            self.match("RP")
            self.match("SEMI")
            return Node("Print", None, args, line)
        if kind == "KEYWORD" and value == "if":
            self.match("KEYWORD")
            self.match("LP")
            cond = self.expr()
            self.match("RP")
            children = [Node("Condition", None, [cond], line), Node("Then", None, [self.statement()], line)]
            if self.at("KEYWORD", "else"):
                else_line = self.match("KEYWORD")[2]
                children.append(Node("Else", None, [self.statement()], else_line))
            return Node("If", None, children, line)
        if kind == "KEYWORD" and value == "while":
            self.match("KEYWORD")
            self.match("LP")
            cond = self.expr()
            self.match("RP")
            body = self.statement()
            return Node(
                "While", None, [Node("Condition", None, [cond], line), Node("Body", None, [body], line)], line
            )
        if kind == "LBRACE":
            self.match("LBRACE")
            statements = []
            while not self.at("RBRACE"):
                if self.at("EOF"):
                    raise CompileError(f"Line {line}: block opened with '{{' is never closed")
                statements.append(self.statement())
            self.match("RBRACE")
            return Node("Block", None, statements, line)
        if kind == "ID":
            name = self.match("ID")[1]
            self.match("ASSIGN")
            e = self.expr()
            self.match("SEMI")
            return Node("Assign", name, [e], line)
        raise CompileError(f"Line {line}: unexpected token '{value or 'end of file'}' at start of statement")

    def declaration(self):
        var_type, line = self.match("KEYWORD")[1], self.peek()[2]
        name = self.match("ID")[1]
        children = []
        if self.at("ASSIGN"):
            self.match("ASSIGN")
            children.append(self.expr())
        self.match("SEMI")
        node = Node("Declare", f"{var_type} {name}", children, line)
        node.var_type, node.name = var_type, name
        return node

    def print_arg(self):
        if self.at("STRING"):
            tok = self.match("STRING")
            return Node("String", tok[1], line=tok[2])
        return self.expr()

    def expr(self):
        return self.logic_or()

    def binary(self, next_level, kind, ops):
        node = next_level()
        while self.at(kind) and self.peek()[1] in ops:
            op = self.match(kind)
            node = Node("BinOp", op[1], [node, next_level()], op[2])
        return node

    def logic_or(self):
        return self.binary(self.logic_and, "LOGIC_OP", ("||",))

    def logic_and(self):
        return self.binary(self.relation, "LOGIC_OP", ("&&",))

    def relation(self):
        node = self.additive()
        if self.at("REL_OP"):
            op = self.match("REL_OP")
            node = Node("BinOp", op[1], [node, self.additive()], op[2])
        return node

    def additive(self):
        return self.binary(self.term, "ARITH_OP", ("+", "-"))

    def term(self):
        return self.binary(self.unary, "ARITH_OP", ("*", "/", "%"))

    def unary(self):
        kind, value, line, _ = self.peek()
        if (kind == "ARITH_OP" and value == "-") or kind == "NOT":
            self.match(kind)
            return Node("UnaryOp", value, [self.unary()], line)
        return self.primary()

    def primary(self):
        kind, value, line, _ = self.peek()
        if kind in ("INT_NUM", "FLOAT_NUM"):
            self.match(kind)
            node = Node("Number", value, line=line)
            node.type = "int" if kind == "INT_NUM" else "float"
            return node
        if kind == "ID":
            self.match("ID")
            return Node("Variable", value, line=line)
        if kind == "LP":
            self.match("LP")
            node = self.expr()
            self.match("RP")
            return node
        raise CompileError(f"Line {line}: unexpected token '{value or 'end of file'}' in expression")
