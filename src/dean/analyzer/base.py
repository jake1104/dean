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
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.ClassDef):
                        self.class_map[node.name] = mod
                        if node.name not in self.hierarchy[mod]["classes"]:
                            self.hierarchy[mod]["classes"].append(node.name)
                    if isinstance(node, ast.FunctionDef):
                        self.func_map[node.name] = mod
                        if node.name not in self.hierarchy[mod]["functions"]:
                            self.hierarchy[mod]["functions"].append(node.name)
                    
                    if isinstance(node, ast.Import):
                        for n in node.names:
                            alias = n.asname or n.name.split('.')[0]
                            self.import_map[mod][alias] = n.name
                    if isinstance(node, ast.ImportFrom) and node.module:
                        for n in node.names:
                            if n.name == "*":
                                self.star_imports[mod].append(node.module)
                            else:
                                alias = n.asname or n.name
                                self.import_map[mod][alias] = f"{node.module}.{n.name}"

            except Exception as e:
                logger.warning(f"Failed to pre-scan {f}: {e}")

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
