"""Graph العلاقات. كل edge ليه confidence: direct / resolved / uncertain وسطر كدليل."""
import networkx as nx

from src.parsing.python_parser import ParsedFile

RANK = {"uncertain": 0, "resolved": 1, "direct": 2}


def module_name(path: str) -> str:
    parts = path[:-3].split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


class CodeGraph:
    def __init__(self, files: list[ParsedFile]):
        self.files = {f.path: f for f in files}
        self.modules = {module_name(f.path): f.path for f in files}
        self.symbols = {f"{f.path}::{s.qualname}": s for f in files for s in f.symbols}
        self.methods: dict[str, list[str]] = {}
        for node, s in self.symbols.items():
            if s.kind == "method":
                self.methods.setdefault(s.qualname.rsplit(".", 1)[-1], []).append(node)
        self.dynamic: set[str] = set()      # nodes فيها getattr أو calls مش معروفة
        self.graph = nx.DiGraph()
        self.graph.add_nodes_from([*self.files, *self.symbols])
        for f in files:
            self._link(f)

    def _edge(self, source, target, kind, confidence, line):
        old = self.graph.get_edge_data(source, target)
        if old is None or RANK[confidence] > RANK[old["confidence"]]:
            self.graph.add_edge(source, target, kind=kind, confidence=confidence, line=line)

    def _find_module(self, name: str) -> str | None:
        if name in self.modules:
            return self.modules[name]
        # repo فيه src/ أو اسم الـ package: ناخد الماتش لو واحد بس
        hits = [p for m, p in self.modules.items() if m and (m.endswith("." + name) or name.endswith("." + m))]
        return hits[0] if len(hits) == 1 else None

    def _imports(self, f: ParsedFile) -> dict[str, tuple[str, str | None]]:
        """الاسم المحلي -> (ملف، symbol أو None لو module)."""
        names = {}
        for imp in f.imports:
            base = imp.module
            if imp.level:                                   # relative import
                package = module_name(f.path).split(".") if module_name(f.path) else []
                if not f.path.endswith("__init__.py"):
                    package = package[:-1]
                package = package[:len(package) - (imp.level - 1)]
                base = ".".join(package + ([imp.module] if imp.module else []))
            if imp.name is None:
                target = self._find_module(base)
                if target:
                    names[imp.alias or base] = (target, None)
                continue
            local = imp.alias or imp.name
            submodule = self._find_module(f"{base}.{imp.name}".lstrip("."))
            target = self._find_module(base) if base else self.modules.get("")
            if submodule:
                names[local] = (submodule, None)
            elif target:
                names[local] = (target, imp.name)
        return names

    def _resolve(self, f, owner, name, imports) -> list[tuple[str, str]]:
        """يرجّع [(node, confidence)] للاسم المستدعى."""
        head, _, rest = name.partition(".")
        if head in ("self", "cls") and owner and rest and "." not in rest:
            found = self._method_in_class(f"{f.path}::{owner.qualname.rsplit('.', 1)[0]}", rest, set())
            if found:
                return [(found, "resolved")]
        local = f"{f.path}::{name}"
        if local in self.symbols:
            return [(local, "resolved")]
        parts = name.split(".")
        for cut in range(len(parts), 0, -1):
            prefix = ".".join(parts[:cut])
            if prefix in imports:
                path, symbol = imports[prefix]
                wanted = ".".join(([symbol] if symbol else []) + parts[cut:])
                node = f"{path}::{wanted}"
                if node in self.symbols:
                    return [(node, "resolved")]
        if "." in name and not name.startswith("<"):        # obj.method: النوع مش معروف
            return [(n, "uncertain") for n in self.methods.get(parts[-1], [])]
        return []

    def _method_in_class(self, class_node, method, seen) -> str | None:
        if class_node in seen or class_node not in self.symbols:
            return None
        seen.add(class_node)
        if f"{class_node}.{method}" in self.symbols:
            return f"{class_node}.{method}"
        path = class_node.split("::")[0]
        imports = self._imports(self.files[path])
        for base in self.symbols[class_node].bases:         # نطلع للأب
            for node, _ in self._resolve(self.files[path], None, base, imports):
                found = self._method_in_class(node, method, seen)
                if found:
                    return found
        return None

    def _link(self, f: ParsedFile) -> None:
        imports = self._imports(f)
        for imp_path, _ in imports.values():
            if imp_path != f.path:
                self._edge(f.path, imp_path, "imports", "direct", 0)
        for s in f.symbols:
            node = f"{f.path}::{s.qualname}"
            parent = f"{f.path}::{s.qualname.rsplit('.', 1)[0]}" if "." in s.qualname else f.path
            self._edge(parent, node, "contains", "direct", s.start_line)
            for base in s.bases:
                for target, confidence in self._resolve(f, None, base, imports):
                    self._edge(node, target, "inherits", confidence, s.start_line)
            for name, line in s.calls:
                if name == "getattr" or name.startswith("<dynamic>"):
                    self.dynamic.add(node)
                for target, confidence in self._resolve(f, s, name, imports):
                    self._edge(node, target, "calls", confidence, line)
        for name, line in f.module_calls:
            for target, confidence in self._resolve(f, None, name, imports):
                self._edge(f.path, target, "calls", confidence, line)

    def _dependants(self, node, allowed, depth) -> dict[str, int]:
        found, frontier = {}, [node]
        for level in range(1, depth + 1):
            next_frontier = []
            for current in frontier:
                for source, _, data in self.graph.in_edges(current, data=True):
                    if data["kind"] in ("calls", "inherits") and data["confidence"] in allowed \
                            and source != node and source not in found:
                        found[source] = level
                        next_frontier.append(source)
            frontier = next_frontier
        return found

    def impact(self, node: str, depth: int = 3) -> dict[str, dict[str, int]]:
        """confirmed: كل السلسلة مؤكدة. possible: فيها حلقة غير مؤكدة."""
        if node not in self.graph:
            raise KeyError(node)
        confirmed = self._dependants(node, {"direct", "resolved"}, depth)
        every = self._dependants(node, {"direct", "resolved", "uncertain"}, depth)
        return {"confirmed": confirmed,
                "possible": {n: d for n, d in every.items() if n not in confirmed}}
