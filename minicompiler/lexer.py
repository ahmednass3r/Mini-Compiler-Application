"""Phase 1: lexical analysis. Turns source code into tokens."""

import re

KEYWORDS = {"int", "float", "if", "else", "while", "read", "print"}


TOKEN_SPEC = [
    ("COMMENT", r"//[^\n]*"),
    ("STRING", r'"[^"\n]*"'),
    ("FLOAT_NUM", r"\d+\.\d+"),
    ("INT_NUM", r"\d+"),
    ("ID", r"[A-Za-z_]\w*"),
    ("REL_OP", r"<=|>=|==|!=|<|>"),
    ("LOGIC_OP", r"&&|\|\|"),
    ("NOT", r"!"),
    ("ASSIGN", r"="),
    ("ARITH_OP", r"[+\-*/%]"),
    ("LP", r"\("),
    ("RP", r"\)"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("SEMI", r";"),
    ("COMMA", r","),
    ("NEWLINE", r"\n"),
    ("SPACE", r"[ \t\r]+"),
    ("ERROR", r"."),
]


MASTER = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))


def lexical_analysis(code):
    tokens, errors = [], []
    line, line_start = 1, 0
    for m in MASTER.finditer(code):
        kind, lexeme = m.lastgroup, m.group()
        col = m.start() - line_start + 1
        if kind == "NEWLINE":
            line, line_start = line + 1, m.end()
        elif kind == "ERROR":
            if lexeme == '"':
                errors.append(f"Line {line}, col {col}: string is not closed")
            else:
                errors.append(f"Line {line}, col {col}: invalid character '{lexeme}'")
        elif kind not in ("SPACE", "COMMENT"):
            if kind == "ID" and lexeme in KEYWORDS:
                kind = "KEYWORD"
            tokens.append((kind, lexeme, line, col))
    tokens.append(("EOF", "", line, 0))
    return tokens, errors
