"""يحوّل ملف Python لـ symbols و imports و calls بأرقام سطور دقيقة (من غير تشغيل الكود)."""
import ast
import io
import re
import tokenize
import warnings
from dataclasses import dataclass, field

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass
class Symbol:
    qualname: str              # مثال: UserService.get_user
    kind: str                  # class / function / method
    start_line: int            # شامل الـ decorators
    end_line: int
    body_line: int             # أول سطر في الـ body
    params: list[str] = field(default_factory=list)
    bases: list[str] = field(default_factory=list)
    calls: list[tuple[str, int]] = field(default_factory=list)   # (الاسم, السطر)
    in_function: bool = False  # متعرف جوه function تانية


@dataclass(frozen=True)
class ImportRef:
    module: str
    name: str | None
    alias: str | None
    level: int                 # عدد النقط في الـ relative import
    line: int


@dataclass
class ParsedFile:
    path: str
    lines: list[str]
    symbols: list[Symbol] = field(default_factory=list)
    imports: list[ImportRef] = field(default_factory=list)
    module_calls: list[tuple[str, int]] = field(default_factory=list)
    error: str | None = None


def dotted_name(node: ast.expr) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    elif isinstance(node, ast.Call) and dotted_name(node.func) == "super":
        parts.append("super()")
    else:
        parts.append("<dynamic>")        # مش هنخمن: مثلاً handlers[key]()
    return ".".join(reversed(parts))


def decode(data: bytes) -> str:
    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
    return data.decode(encoding)


def split_lines(text: str) -> list[str]:
    lines = re.split(r"\r\n|\r|\n", text)   # نفس عدّ السطور بتاع ast (مش splitlines)
    return lines[:-1] if lines and lines[-1] == "" else lines


def _visit(node, parsed: ParsedFile, scope: list[str], owner: Symbol | None,
           in_class: bool, in_function: bool) -> None:
    if isinstance(node, (*FUNCTIONS, ast.ClassDef)):
        is_class = isinstance(node, ast.ClassDef)
        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
        symbol = Symbol(
            qualname=".".join(scope + [node.name]),
            kind="class" if is_class else ("method" if in_class else "function"),
            start_line=start, end_line=node.end_lineno,
            body_line=node.body[0].lineno, in_function=in_function)
        if is_class:
            symbol.bases = [dotted_name(b) for b in node.bases]
        else:
            a = node.args
            every = a.posonlyargs + a.args + ([a.vararg] if a.vararg else []) \
                + a.kwonlyargs + ([a.kwarg] if a.kwarg else [])
            symbol.params = [p.arg for p in every]
        parsed.symbols.append(symbol)
        for child in ast.iter_child_nodes(node):
            _visit(child, parsed, scope + [node.name], symbol, is_class,
                   in_function or not is_class)
        return
    if isinstance(node, ast.Import):
        parsed.imports += [ImportRef(n.name, None, n.asname, 0, node.lineno) for n in node.names]
    elif isinstance(node, ast.ImportFrom):
        parsed.imports += [ImportRef(node.module or "", n.name, n.asname, node.level, node.lineno)
                           for n in node.names]
    elif isinstance(node, ast.Call):
        target = owner.calls if owner else parsed.module_calls
        target.append((dotted_name(node.func), node.lineno))
    for child in ast.iter_child_nodes(node):
        _visit(child, parsed, scope, owner, in_class, in_function)


def parse_source(path: str, data: bytes) -> ParsedFile:
    try:
        text = decode(data)
    except (SyntaxError, UnicodeDecodeError, LookupError) as error:
        return ParsedFile(path, [], error=f"encoding: {error}")
    parsed = ParsedFile(path, split_lines(text))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            _visit(ast.parse(text.lstrip("\ufeff")), parsed, [], None, False, False)
    except (SyntaxError, ValueError, RecursionError) as error:
        parsed.symbols, parsed.imports, parsed.module_calls = [], [], []
        parsed.error = f"{type(error).__name__}: {error}"      # الملف يفضل متاح كنص
    return parsed
