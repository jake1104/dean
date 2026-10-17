import sys
import logging
from pathlib import Path

logger = logging.getLogger("dean")

class PythonProjectAnalyzer:
    """
    Analyzes a Python project to extract structural information and dependencies.
    """
    def __init__(self, root, internal_only=True, full_graph=False):
        self.root = Path(root).resolve()
        if self.root.is_file():
            self.root = self.root.parent
            self.files = [Path(root).resolve()]
        else:
            self.files = []
            ignore_dirs = {".venv", "venv", "env", "site-packages", "__pycache__", ".git", ".pytest_cache"}
            for f in self.root.rglob("*.py"):
                rel_parts = set(f.relative_to(self.root).parts)
                if not (rel_parts & ignore_dirs):
                    self.files.append(f)

        self.internal_only = internal_only
        self.full_graph = full_graph

        self.module_map = {}
        self.class_map = {}   # {class_name: module_name}
        self.func_map = {}    # {func_name: module_name}
        self.import_map = {}  # {module_name: {alias: source_module}}
        self.hierarchy = {}   # {module_name: {"classes": [], "functions": []}}
        self.star_imports = {} # {module_name: [source_module, ...]}
        self.loc_map = {}     # {module_name: loc_count}

        self._pre_scan()

        self.stdlib = set(sys.builtin_module_names)
        if hasattr(sys, "stdlib_module_names"):
            self.stdlib.update(sys.stdlib_module_names)

    def _pre_scan(self):
        import ast
        root_name = self.root.name
        self._trees = {}
        self._contents = {}
        for f in self.files:
            try:
                rel = f.relative_to(self.root).with_suffix("")
                parts = list(rel.parts)
                if parts and parts[0] == "src":
                    parts = parts[1:]

                mod = ".".join(parts)
                if not mod:
                    mod = root_name
                if mod.endswith(".__init__"):
                    mod = mod[:-9]

                self.module_map[mod] = f
                if mod not in self.hierarchy:
                    self.hierarchy[mod] = {"classes": [], "functions": []}

                self.import_map[mod] = {}
                self.star_imports[mod] = []

                content = f.read_text(encoding="utf-8", errors="replace")
                self.loc_map[mod] = len(content.splitlines())
                self._contents[mod] = content
                tree = ast.parse(content)
                self._trees[mod] = tree
                for node in ast.walk(tree):
                    if isinstance(node, ast.ClassDef):
                        self.class_map.setdefault(node.name, [])
                        if mod not in self.class_map[node.name]:
                            self.class_map[node.name].append(mod)
                        if node.name not in self.hierarchy[mod]["classes"]:
                            self.hierarchy[mod]["classes"].append(node.name)
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.func_map.setdefault(node.name, [])
                        if mod not in self.func_map[node.name]:
                            self.func_map[node.name].append(mod)
                        if node.name not in self.hierarchy[mod]["functions"]:
                            self.hierarchy[mod]["functions"].append(node.name)

                    if isinstance(node, ast.Import):
                        for n in node.names:
                            if n.asname:
                                self.import_map[mod][n.asname] = n.name
                            else:
                                # `import a.b` binds top-level `a`, not `a.b`
                                top = n.name.split('.')[0]
                                self.import_map[mod][top] = top
                    if isinstance(node, ast.ImportFrom):
                        abs_base = self._resolve_import_from(mod, node)
                        for n in node.names:
                            if n.name == "*":
                                if abs_base:
                                    self.star_imports[mod].append(abs_base)
                            else:
                                alias = n.asname or n.name
                                if abs_base:
                                    self.import_map[mod][alias] = f"{abs_base}.{n.name}"
                                elif node.module:
                                    self.import_map[mod][alias] = f"{node.module}.{n.name}"

            except Exception as e:
                logger.warning(f"Failed to pre-scan {f}: {e}")

    def _resolve_import_from(self, current_module, node):
        """Resolve ImportFrom (incl. relative) to absolute module base."""
        if node.level == 0:
            return node.module or ""
        parts = current_module.split(".")
        # package context: if current file is __init__ equivalent, keep full;
        # else drop leaf module for relative resolution
        # Heuristic: drop (level) trailing parts, but keep at least top package
        if len(parts) >= node.level:
            parent_parts = parts[:len(parts) - node.level]
        else:
            parent_parts = []
        if node.module:
            return ".".join(parent_parts + [node.module]) if parent_parts else node.module
        return ".".join(parent_parts)

    def is_internal(self, name):
        from .resolver import is_internal
        return is_internal(self, name)

    def _resolve_name(self, current_module, identifier):
        from .resolver import resolve_name
        return resolve_name(self, current_module, identifier)

    def analyze(self):
        from .scanner import analyze_project
        return analyze_project(self)

    # Hooks for modular parts
    def calculate_audit_score(self):
        from .health import calculate_audit_score
        return calculate_audit_score(self)

    def find_dead_code(self):
        from .dead_code import find_dead_code
        return find_dead_code(self)

    def find_cycles(self):
        from .graph_metrics import find_sccs
        return find_sccs(self)

    def find_impact(self, target_name):
        from .impact import find_impact
        return find_impact(self, target_name)

    def find_layer_violations(self, layers=None):
        from .rules import find_layer_violations
        return find_layer_violations(self, layers)
