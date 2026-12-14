"""Tkinter GUI that shows the result of every compiler phase."""

import re
import tkinter as tk
from tkinter import filedialog, simpledialog, ttk

from .compiler import compile_program
from .examples import EXAMPLES
from .ir import count_instr, format_num, instr_text, is_temp, quadruples, tac_lines
from .optimizer import basic_blocks
from .vm import RuntimeErr, VirtualMachine

PHASES = [
    "Lexical Analysis",
    "Syntax Analysis",
    "Semantic Analysis",
    "Intermediate Code",
    "Optimization",
    "Code Generation",
    "Run Program",
]


TAB_NAMES = [
    "1. Lexical",
    "2. Syntax",
    "3. Semantic",
    "4. Intermediate",
    "5. Optimization",
    "6. Code Gen",
    "7. Run",
]


GRAMMAR = """program    → statement*
statement  → declaration
           | ID '=' expr ';'
           | read '(' ID ')' ';'
           | print '(' arg (',' arg)* ')' ';'
           | if '(' expr ')' statement
                [ else statement ]
           | while '(' expr ')' statement
           | '{' statement* '}'
declaration→ (int | float) ID [ '=' expr ] ';'
arg        → STRING | expr

expr       → and_expr ( '||' and_expr )*
and_expr   → relation ( '&&' relation )*
relation   → sum [ relop sum ]
sum        → term ( ('+' | '-') term )*
term       → unary ( ('*' | '/' | '%') unary )*
unary      → ('-' | '!') unary | primary
primary    → NUMBER | ID | '(' expr ')'
relop      → < | <= | > | >= | == | !="""


INSTRUCTION_SET = [
    ("MOV R0, x", "R0 = x"),
    ("MOV x, R0", "x = R0"),
    ("ADD / SUB R0, x", "R0 = R0 + x  /  R0 - x"),
    ("MUL / DIV / MOD", "R0 = R0 * x, / x, % x"),
    ("LT LE GT GE EQ NE", "compare, R0 = 1 or 0"),
    ("AND / OR R0, x", "logical and / or"),
    ("JMP L", "jump to label L"),
    ("JZ R0, L", "jump to L if R0 = 0"),
    ("IN R0", "read input into R0"),
    ("OUT / OUTF R0", "print R0 (int / float)"),
    ('OUTS "text"', "print a text"),
    ("OUTLN", "end the output line"),
    ("HALT", "stop the program"),
]


PASS_INFO = {
    "Constant Folding + Propagation": "Calculates constant expressions at compile time and replaces variables "
    "that hold a known constant with the constant itself.",
    "Common Subexpression Elimination": "If the same expression was already calculated in the block, "
    "the earlier result is reused instead of calculating it again.",
    "Copy Propagation": "Replaces copies like t5 = t3 with the original value, and merges a temporary "
    "into the variable it is copied to.",
    "Dead Code + Jump Elimination": "Removes values that are never used, unreachable code, "
    "conditions that are always true/false, and useless jumps and labels.",
}


SHORT_PASS = {
    "Constant Folding + Propagation": "Constant Folding",
    "Common Subexpression Elimination": "Common Subexpr.",
    "Copy Propagation": "Copy Propagation",
    "Dead Code + Jump Elimination": "Dead Code",
}


BG, PANEL, ACCENT = "#f4f6fb", "#ffffff", "#2f5d9e"


OK, FAIL, WAIT, WARN = "#2e8b57", "#c0392b", "#9aa3b0", "#8a6d00"


MONO = ("DejaVu Sans Mono", 10)


SANS = "DejaVu Sans"


class CompilerGUI:
    def __init__(self, root):
        self.root = root
        self.result = None
        self.shown = 0
        self.file_path = None
        root.title("Mini Compiler")
        root.geometry("1320x860")
        root.minsize(1100, 700)
        root.configure(bg=BG)
        self.setup_style()
        self.build_header()
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        self.build_left(body)
        self.build_right(body)
        self.status = tk.Label(root, anchor="w", bg="#e6eaf2", fg="#333", font=(SANS, 10), padx=10, pady=4)
        self.status.pack(fill="x", side="bottom")
        self.load_example(list(EXAMPLES)[0])

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(12, 5), font=(SANS, 10))
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACCENT)])
        style.configure("Inner.TNotebook", background=PANEL)
        style.configure("Inner.TNotebook.Tab", padding=(8, 3), font=(SANS, 9))
        style.configure("Treeview", font=MONO, rowheight=21)
        style.configure("Treeview.Heading", font=(SANS, 10, "bold"), background="#e6eaf2")
        style.configure("TButton", font=(SANS, 10), padding=(8, 4))
        style.configure("Accent.TButton", foreground="white", background=ACCENT)
        style.map("Accent.TButton", background=[("active", "#24497d")])
        style.configure("Run.TButton", foreground="white", background=OK)
        style.map("Run.TButton", background=[("active", "#226b43")])

    def build_header(self):
        header = tk.Frame(self.root, bg=ACCENT)
        header.pack(fill="x", pady=(0, 10))
        tk.Label(
            header, text="Mini Compiler", bg=ACCENT, fg="white", font=(SANS, 16, "bold"), padx=14, pady=8
        ).pack(side="left")
        tk.Label(
            header,
            text="Lexical → Syntax → Semantic → Intermediate Code → Optimization → Code Generation → Run",
            bg=ACCENT,
            fg="#dce6f5",
            font=(SANS, 10),
        ).pack(side="left", padx=10)

    def build_left(self, body):
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="y", padx=(0, 10))
        top = tk.Frame(left, bg=BG)
        top.pack(fill="x")
        tk.Label(top, text="Source Code", bg=BG, font=(SANS, 11, "bold")).pack(side="left")
        ttk.Button(top, text="Save", command=self.save_file).pack(side="right")
        ttk.Button(top, text="Open", command=self.open_file).pack(side="right", padx=4)
        self.example_var = tk.StringVar(value=list(EXAMPLES)[0])
        menu = ttk.Combobox(
            left, textvariable=self.example_var, values=list(EXAMPLES), state="readonly", width=40
        )
        menu.pack(anchor="w", pady=(4, 6), fill="x")
        menu.bind("<<ComboboxSelected>>", lambda e: self.load_example(self.example_var.get()))

        edit = tk.Frame(left, bg=BG)
        edit.pack(fill="x")
        self.gutter = tk.Text(
            edit, width=3, font=MONO, bg="#e9edf4", fg="#7a8494", relief="flat", padx=4, pady=6, takefocus=0
        )
        self.gutter.pack(side="left", fill="y")
        self.editor = tk.Text(
            edit,
            width=40,
            height=22,
            font=MONO,
            bg=PANEL,
            relief="solid",
            bd=1,
            undo=True,
            padx=6,
            pady=6,
            wrap="none",
        )
        bar = ttk.Scrollbar(edit, orient="vertical", command=self.scroll_both)
        self.editor.configure(yscrollcommand=lambda *a: (bar.set(*a), self.gutter.yview_moveto(a[0])))
        self.editor.pack(side="left", fill="both", expand=True)
        bar.pack(side="left", fill="y")
        self.editor.tag_configure("errline", background="#fbd9d6")
        self.editor.bind("<<Modified>>", self.on_edit)
        self.editor.bind("<KeyRelease>", lambda e: self.update_gutter())

        row = tk.Frame(left, bg=BG)
        row.pack(fill="x", pady=(8, 2))
        tk.Label(row, text="Input for read():", bg=BG, font=(SANS, 10)).pack(side="left")
        self.input_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.input_var, font=MONO).pack(
            side="left", fill="x", expand=True, padx=6
        )

        buttons = tk.Frame(left, bg=BG)
        buttons.pack(fill="x", pady=6)
        ttk.Button(buttons, text="▶ Compile", style="Accent.TButton", command=self.compile_all).pack(
            side="left"
        )
        ttk.Button(buttons, text="Next Step", command=self.next_step).pack(side="left", padx=5)
        ttk.Button(buttons, text="⚡ Run", style="Run.TButton", command=self.run_all).pack(side="left")
        ttk.Button(buttons, text="Reset", command=self.reset).pack(side="left", padx=5)

        tk.Label(left, text="Phases", bg=BG, font=(SANS, 11, "bold")).pack(anchor="w", pady=(4, 2))
        self.phase_labels = []
        for i, name in enumerate(PHASES):
            lbl = tk.Label(
                left, text=f"○  {i + 1}. {name}", bg=BG, fg=WAIT, font=(SANS, 10), anchor="w", cursor="hand2"
            )
            lbl.pack(fill="x", pady=1)
            lbl.bind("<Button-1>", lambda e, k=i: self.tabs.select(k))
            self.phase_labels.append(lbl)

    def build_right(self, body):
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(side="left", fill="both", expand=True)
        self.pages = []
        for name in TAB_NAMES:
            frame = tk.Frame(self.tabs, bg=PANEL)
            self.tabs.add(frame, text=name)
            self.pages.append(frame)

    def scroll_both(self, *args):
        self.editor.yview(*args)
        self.gutter.yview(*args)

    def update_gutter(self):
        lines = int(self.editor.index("end-1c").split(".")[0])
        self.gutter.config(state="normal")
        self.gutter.delete("1.0", "end")
        self.gutter.insert("1.0", "\n".join(str(i) for i in range(1, lines + 1)))
        self.gutter.config(state="disabled")
        self.gutter.yview_moveto(self.editor.yview()[0])

    def on_edit(self, event):
        if self.editor.edit_modified():
            self.editor.edit_modified(False)
            self.update_gutter()
            if self.result is not None:
                self.reset()

    def set_code(self, text):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.edit_modified(False)
        self.update_gutter()
        self.reset()

    def load_example(self, name):
        code, inputs = EXAMPLES[name]
        self.input_var.set(inputs)
        self.file_path = None
        self.set_code(code)

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Mini language", "*.mc *.txt"), ("All files", "*.*")])
        if path:
            with open(path, encoding="utf-8") as f:
                self.set_code(f.read())
            self.file_path = path
            self.status.config(text=f"Opened {path}", fg="#333")

    def save_file(self):
        path = self.file_path or filedialog.asksaveasfilename(
            defaultextension=".mc", filetypes=[("Mini language", "*.mc"), ("Text", "*.txt")]
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.editor.get("1.0", "end-1c"))
            self.file_path = path
            self.status.config(text=f"Saved to {path}", fg="#333")

    def reset(self):
        self.result, self.shown = None, 0
        self.editor.tag_remove("errline", "1.0", "end")
        for page in self.pages:
            for w in page.winfo_children():
                w.destroy()
            tk.Label(page, text="This phase has not run yet.", bg=PANEL, fg=WAIT, font=(SANS, 11)).pack(
                expand=True
            )
        for i, lbl in enumerate(self.phase_labels):
            lbl.config(text=f"○  {i + 1}. {PHASES[i]}", fg=WAIT)
        self.tabs.select(0)
        self.status.config(text="Write a program and press Compile, Next Step or Run.", fg="#333")

    def ensure_compiled(self):
        if self.result is None:
            self.result = compile_program(self.editor.get("1.0", "end"))
            self.shown = 0

    def compile_all(self):
        self.ensure_compiled()
        while self.shown < 6 and self.next_step(select=False):
            pass
        self.tabs.select(max(self.shown - 1, 0))

    def run_all(self):
        self.compile_all()
        if self.shown == 6:
            self.next_step()

    def next_step(self, select=True):
        self.ensure_compiled()
        failed = self.result["failed_at"]
        if self.shown >= len(PHASES) or (failed is not None and self.shown > failed):
            return False
        k = self.shown
        page = self.pages[k]
        for w in page.winfo_children():
            w.destroy()
        steps = [
            self.show_lexical,
            self.show_syntax,
            self.show_semantic,
            self.show_tac,
            self.show_optimization,
            self.show_codegen,
            self.show_run,
        ]
        ok = steps[k](page)
        mark = "✔" if ok else "✘"
        self.phase_labels[k].config(text=f"{mark}  {k + 1}. {PHASES[k]}", fg=OK if ok else FAIL)
        self.shown += 1
        if select:
            self.tabs.select(k)
        if not ok:
            stage = "the program stopped with a runtime error" if k == 6 else f"error in {PHASES[k]}"
            self.status.config(text=f"Stopped: {stage}.", fg=FAIL)
            for j in range(k + 1, len(PHASES)):
                self.phase_labels[j].config(text=f"–  {j + 1}. {PHASES[j]}", fg=WAIT)
            return False
        if k == 5:
            self.status.config(
                text="Compilation finished successfully. Press Run to execute the program.", fg=OK
            )
        elif k == 6:
            self.status.config(text="Program executed successfully.", fg=OK)
        else:
            self.status.config(text=f"Step {k + 1} of {len(PHASES)} done: {PHASES[k]}.", fg="#333")
        return True

    def mark_error_line(self, message):
        m = re.match(r"Line (\d+)", message)
        if m:
            line = m.group(1)
            self.editor.tag_add("errline", f"{line}.0", f"{line}.end+1c")
            self.editor.see(f"{line}.0")

    def title(self, parent, text, color=ACCENT):
        tk.Label(parent, text=text, bg=PANEL, fg=color, font=(SANS, 11, "bold"), anchor="w").pack(
            fill="x", padx=10, pady=(8, 4)
        )

    def table(self, parent, columns, rows, widths, height=None, expand=True):
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill="both", expand=expand, padx=10, pady=(0, 6))
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height or 10)
        for c, w in zip(columns, widths):
            tree.heading(c, text=c)
            tree.column(c, width=w, anchor="w", stretch=True)
        for r in rows:
            tree.insert("", "end", values=r)
        bar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        return tree

    def text(
        self, parent, content, color="#222", expand=True, height=None, font=MONO, bg="#fafbfd", wrap="none"
    ):
        box = tk.Text(
            parent,
            font=font,
            bg=bg,
            relief="solid",
            bd=1,
            padx=8,
            pady=6,
            fg=color,
            height=height or 10,
            wrap=wrap,
        )
        box.insert("1.0", content)
        box.config(state="disabled")
        box.pack(fill="both", expand=expand, padx=10, pady=(0, 8))
        return box

    def columns(self, page, weights):
        frame = tk.Frame(page, bg=PANEL)
        frame.pack(fill="both", expand=True)
        cols = []
        for i, w in enumerate(weights):
            col = tk.Frame(frame, bg=PANEL)
            col.grid(row=0, column=i, sticky="nsew")
            frame.columnconfigure(i, weight=w, uniform="c")
            cols.append(col)
        frame.rowconfigure(0, weight=1)
        return cols

    def show_lexical(self, page):
        tokens = self.result["tokens"][:-1]
        errors = self.result["lex_errors"]
        left, right = self.columns(page, [3, 1])
        self.title(left, f"Tokens ({len(tokens)})")
        self.table(
            left,
            ("#", "Lexeme", "Token", "Line", "Col"),
            [(i, t[1], t[0], t[2], t[3]) for i, t in enumerate(tokens, 1)],
            (45, 160, 120, 55, 55),
        )
        counts = {}
        for t in tokens:
            counts[t[0]] = counts.get(t[0], 0) + 1
        self.title(right, "Token Summary")
        self.table(right, ("Token", "Count"), sorted(counts.items(), key=lambda x: -x[1]), (110, 60))
        self.title(page, "Lexical Errors", FAIL if errors else ACCENT)
        self.text(
            page, "\n".join(errors) or "No lexical errors.", FAIL if errors else OK, expand=False, height=3
        )
        if errors:
            self.mark_error_line(errors[0])
        return not errors

    def show_syntax(self, page):
        if "syntax_error" in self.result:
            message = self.result["syntax_error"]
            line_no = int(re.match(r"Line (\d+)", message).group(1))
            source = self.editor.get("1.0", "end").splitlines()
            line_text = source[line_no - 1] if line_no <= len(source) else ""
            self.title(page, "Syntax Error", FAIL)
            self.text(page, f"{message}\n\n  {line_no} | {line_text}", FAIL, expand=False, height=5)
            self.title(page, "Grammar of the language")
            self.text(page, GRAMMAR, font=("DejaVu Sans Mono", 9))
            self.mark_error_line(message)
            return False
        self.draw_syntax(page, False)
        return True

    def draw_syntax(self, page, annotated):
        for w in page.winfo_children():
            w.destroy()
        left, right = self.columns(page, [1, 1])
        if annotated:
            self.title(left, "Annotated Syntax Tree (with types)")
        else:
            self.title(left, "Abstract Syntax Tree")
        frame = tk.Frame(left, bg=PANEL)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        tree = ttk.Treeview(frame, show="tree")
        bar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)

        def add(parent, node):
            item = tree.insert(parent, "end", text=node.label(annotated), open=True)
            for child in node.children:
                add(item, child)

        add("", self.result["tree"])
        tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.title(right, "Grammar")
        self.text(right, GRAMMAR, font=("DejaVu Sans Mono", 9))

    def show_semantic(self, page):
        symbols, errors = self.result["symbols"], self.result["sem_errors"]
        warnings = self.result["sem_warnings"]
        self.title(page, "Symbol Table")
        rows = [(s.name, s.internal, s.type, s.scope, s.line, "yes" if s.used else "no") for s in symbols]
        self.table(
            page,
            ("Name", "Internal name", "Type", "Scope level", "Declared at line", "Used"),
            rows,
            (110, 120, 80, 100, 130, 60),
            height=min(max(len(rows), 3), 9),
            expand=False,
        )
        self.title(page, f"Semantic Errors ({len(errors)})", FAIL if errors else ACCENT)
        self.text(
            page,
            "\n".join(errors) or "No semantic errors. All variables are declared and the types are correct.",
            FAIL if errors else OK,
            expand=False,
            height=5,
        )
        self.title(page, f"Warnings ({len(warnings)})", WARN)
        self.text(page, "\n".join(warnings) or "None.", WARN, expand=True, height=3)
        if errors:
            self.mark_error_line(errors[0])
        else:
            self.draw_syntax(self.pages[1], True)
        return not errors

    def code_view(self, parent, lines, height=None, expand=True):
        box = tk.Text(
            parent,
            font=MONO,
            bg="#fafbfd",
            relief="solid",
            bd=1,
            padx=8,
            pady=6,
            height=height or 10,
            wrap="none",
        )
        box.tag_configure("label", foreground="#7b2d8e", font=("DejaVu Sans Mono", 10, "bold"))
        box.tag_configure("jump", foreground="#b35c00")
        box.tag_configure("io", foreground="#1f7a4d")
        for line in lines:
            tag = None
            body = line.split(":", 1)[-1].strip() if not line.strip().endswith(":") else ""
            if line.strip().endswith(":"):
                tag = "label"
            elif body.startswith(("goto", "ifFalse")):
                tag = "jump"
            elif body.startswith(("read", "print")):
                tag = "io"
            box.insert("end", line + "\n", tag)
        box.config(state="disabled")
        box.pack(fill="both", expand=expand, padx=10, pady=(0, 8))
        return box

    def show_tac(self, page):
        code = self.result["tac"]
        left, right = self.columns(page, [1, 1])
        self.title(left, f"Three-Address Code ({count_instr(code)} instructions)")
        self.code_view(left, tac_lines(code))
        self.title(right, "Quadruples")
        self.table(
            right,
            ("#", "op", "arg1", "arg2", "result"),
            [(i,) + q for i, q in enumerate(quadruples(code))],
            (40, 70, 110, 70, 80),
        )
        return True

    def show_optimization(self, page):
        original, steps = self.result["tac"], self.result["opt_steps"]
        final = steps[-1][1]
        before, after = count_instr(original), count_instr(final)
        saved = round(100 * (before - after) / before) if before else 0
        self.title(page, f"Optimization: {before} → {after} instructions  ({saved}% smaller)")
        inner = ttk.Notebook(page, style="Inner.TNotebook")
        inner.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        summary = tk.Frame(inner, bg=PANEL)
        inner.add(summary, text="Summary")
        rows, prev = [], original
        for name, code in steps:
            rows.append((name, count_instr(prev), count_instr(code), count_instr(prev) - count_instr(code)))
            prev = code
        self.title(summary, "Passes (applied in order)")
        self.table(
            summary, ("Pass", "Before", "After", "Removed"), rows, (300, 80, 80, 80), height=4, expand=False
        )
        self.title(summary, "What each pass does")
        info = "\n\n".join(f"{i}) {n}:\n   {PASS_INFO[n]}" for i, (n, _) in enumerate(steps, 1))
        self.text(summary, info, font=(SANS, 10), bg=PANEL, wrap="word")

        blocks_tab = tk.Frame(inner, bg=PANEL)
        inner.add(blocks_tab, text="Basic Blocks")
        self.title(blocks_tab, "Basic blocks (passes 1-3 work inside each block)")
        lines = []
        for i, block in enumerate(basic_blocks(original), 1):
            lines.append(f"── B{i} " + "─" * 30)
            lines += [("     " if ins[0] == "label" else "   ") + instr_text(ins) for ins in block]
        self.code_view(blocks_tab, lines)

        prev = original
        for i, (name, code) in enumerate(steps, 1):
            tab = tk.Frame(inner, bg=PANEL)
            inner.add(tab, text=f"{i}. {SHORT_PASS[name]}")
            self.diff_view(tab, name, prev, code)
            prev = code
        return True

    def diff_view(self, tab, name, before, after):
        tk.Label(
            tab,
            text=PASS_INFO[name],
            bg=PANEL,
            fg="#444",
            font=(SANS, 9),
            wraplength=700,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 2))
        left, right = self.columns(tab, [1, 1])
        before_texts = [instr_text(i) for i in before]
        after_texts = [instr_text(i) for i in after]
        for col, title, code, other, tag, color in (
            (left, f"Before ({count_instr(before)})", before, set(after_texts), "removed", "#fbd9d6"),
            (right, f"After ({count_instr(after)})", after, set(before_texts), "added", "#d6f3df"),
        ):
            self.title(col, title)
            box = tk.Text(
                col, font=MONO, bg="#fafbfd", relief="solid", bd=1, padx=6, pady=6, wrap="none", height=10
            )
            box.tag_configure(tag, background=color)
            for line, ins in zip(tac_lines(code), code):
                box.insert("end", line + "\n", tag if instr_text(ins) not in other else None)
            box.config(state="disabled")
            box.pack(fill="both", expand=True, padx=10, pady=(0, 8))

    def show_codegen(self, page):
        asm = self.result["asm"]
        left, right = self.columns(page, [1, 1])
        count = sum(1 for a in asm if not a.endswith(":"))
        self.title(left, f"Target Code - Assembly ({count} instructions)")
        box = tk.Text(left, font=MONO, bg="#fafbfd", relief="solid", bd=1, padx=8, pady=6, wrap="none")
        box.tag_configure("label", foreground="#7b2d8e", font=("DejaVu Sans Mono", 10, "bold"))
        box.tag_configure("op", foreground="#2f5d9e", font=("DejaVu Sans Mono", 10, "bold"))
        box.tag_configure("jump", foreground="#b35c00", font=("DejaVu Sans Mono", 10, "bold"))
        box.tag_configure("num", foreground="#666666")
        n = 0
        for line in asm:
            if line.endswith(":"):
                box.insert("end", f"       {line}\n", "label")
                continue
            n += 1
            op, _, rest = line.partition(" ")
            box.insert("end", f"{n:>4}:    ")
            box.insert("end", f"{op:<6}", "jump" if op in ("JMP", "JZ", "HALT") else "op")
            box.insert("end", rest.strip() + "\n")
        box.config(state="disabled")
        box.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.title(right, "Instruction Set")
        self.table(right, ("Instruction", "Meaning"), INSTRUCTION_SET, (160, 230))
        return True

    def ask_input(self):
        if self.input_queue:
            return self.input_queue.pop(0)
        value = simpledialog.askstring("Input", "Enter a value for read():", parent=self.root)
        if value is not None:
            self.inputs_used.append(value)
        return value

    def show_run(self, page):
        self.input_queue = [v for v in re.split(r"[\s,]+", self.input_var.get()) if v]
        self.inputs_used = list(self.input_queue)
        vm = VirtualMachine(self.result["asm"], self.ask_input)
        error = None
        try:
            vm.run()
        except RuntimeErr as e:
            error = str(e)
            if vm.line_parts:
                vm.output.append(" ".join(vm.line_parts))
        used = self.inputs_used[: len(self.inputs_used) - len(self.input_queue)]
        left, right = self.columns(page, [3, 2])
        self.title(left, "Program Output")
        lines = [f"> input: {' '.join(used) if used else '(none)'}", ""] + vm.output
        if error:
            lines += ["", f"Runtime error: {error}"]
        box = self.text(left, "\n".join(lines), "#d7f5d0", bg="#1e2430", font=("DejaVu Sans Mono", 11))
        box.config(state="normal")
        box.tag_configure("err", foreground="#ff8a80")
        box.tag_configure("dim", foreground="#8fa0b8")
        box.tag_add("dim", "1.0", "1.end")
        if error:
            box.tag_add("err", "end-2l", "end")
        box.config(state="disabled")
        self.title(right, "Final Variable Values")
        values = [(k, format_num(v)) for k, v in vm.memory.items() if not is_temp(k)]
        self.table(right, ("Variable", "Value"), values, (150, 150))
        self.title(right, "Execution")
        stats = f"Instructions executed: {vm.steps}\nProgram size: {sum(1 for p in vm.program)} instructions"
        self.text(right, stats, expand=False, height=2)
        return error is None


def main():
    root = tk.Tk()
    CompilerGUI(root)
    root.mainloop()
