import ast
import logging

logger = logging.getLogger("dean")


def _dotted(node):
    """Build dotted name for Name/Attribute chains of any depth. None if unresolvable."""
    parts = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def _base_name(node):
    """Unwrap Subscript (e.g. Generic[T]) to inner dotted name."""
    while isinstance(node, ast.Subscript):
        node = node.value
    return _dotted(node)


def analyze_project(analyzer):
    data = {
        "files": set(analyzer.module_map.keys()),
        "hierarchy": analyzer.hierarchy,
        "imports": [],
        "inheritance": [],
        "creates": [],
        "calls": [],
        "external_imports": [],
    }
    usage_map = {}

    # --- one-time indexes (was rebuilt + resorted per import node) ---
    module_set = set(analyzer.module_map.keys())
    prefix_set = set()
    for m in module_set:
        segs = m.split(".")
        for i in range(1, len(segs)):
            prefix_set.add(".".join(segs[:i]))
    # longest-first for specificity without re-sorting per node
    sorted_modules = sorted(module_set, key=len, reverse=True)
    stdlib = analyzer.stdlib

    def is_internal_fast(name):
        if not name:
            return False
        if name in module_set or name in prefix_set:
            return True
        # name is deeper than a known module: strip to prefixes
        segs = name.split(".")
        for i in range(len(segs) - 1, 0, -1):
            if ".".join(segs[:i]) in module_set:
                return True
        return False

    def mark_used(dotted, user):
        if not dotted:
            return
        usage_map.setdefault(dotted.split(".")[-1], []).append(user)
        # also record full dotted for precise dead-code matching later
        usage_map.setdefault(dotted, []).append(user)

    trees = getattr(analyzer, "_trees", None) or {}
    contents_ok = True
    for module_name, file in analyzer.module_map.items():
        try:
            tree = trees.get(module_name)
            if tree is None:
                content = file.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(content)
        except Exception as e:
            logger.error(f"Error parsing {file}: {e}")
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.name
                    if not name:
                        continue
                    if name in stdlib or name == "builtins":
                        continue
                    if not is_internal_fast(name):
                        data["external_imports"].append((module_name, name))
                        if analyzer.internal_only:
                            continue
                    matched = False
                    for internal in sorted_modules:
                        if name == internal or name.startswith(internal + "."):
                            data["imports"].append((module_name, internal))
                            matched = True
                            break
                    # NOTE: reverse match (internal.startswith(name)) removed:
                    # `import dean` must not fan out to every dean.* submodule.
                    if not matched:
                        target, ttype = analyzer._resolve_name(module_name, name)
                        if target and target in module_set:
                            data["imports"].append((module_name, target))
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    parts = module_name.split(".")
                    cut = parts[:len(parts) - node.level] if len(parts) >= node.level else []
                    base_mod = node.module or ""
                    full_base = ".".join(cut + [base_mod]) if base_mod else ".".join(cut)
                else:
                    full_base = node.module or ""
                if not full_base:
                    # `from . import sibling` -> each name is its own submodule
                    if node.level > 0:
                        for n in node.names:
                            if n.name == "*":
                                continue
                            sub = ".".join(
                                (module_name.split(".")[:len(module_name.split(".")) - node.level] or [""])
                                + [n.asname or n.name]
                            ).strip(".")
                            if sub and is_internal_fast(sub):
                                data["imports"].append((module_name, sub))
                            mark_used(n.asname or n.name, module_name)
                    continue
                if full_base in stdlib or full_base == "builtins":
                    continue
                if not is_internal_fast(full_base):
                    data["external_imports"].append((module_name, full_base))
                    if analyzer.internal_only:
                        continue
                matched = False
                for internal in sorted_modules:
                    if full_base == internal or full_base.startswith(internal + "."):
                        data["imports"].append((module_name, internal))
                        matched = True
                        break
                for n in node.names:
                    if n.name != "*":
                        mark_used(n.asname or n.name, module_name)

            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    target_name = _base_name(base)
                    if not target_name:
                        continue
                    target, _ = analyzer._resolve_name(module_name, target_name)
                    if target:
                        data["inheritance"].append((target, target_name.split(".")[-1]))
                        mark_used(target_name, module_name)

            if isinstance(node, ast.Call):
                target_name = _dotted(node.func)
                if not target_name:
                    continue
                # skip super().x() wrapper noise: record inner usage only
                if target_name.startswith("super."):
                    continue
                target, ttype = analyzer._resolve_name(module_name, target_name)
                if ttype == "internal_class":
                    data["creates"].append((module_name, target_name.split(".")[-1]))
                    mark_used(target_name, module_name)
                elif ttype == "internal_func" and analyzer.full_graph:
                    data["calls"].append((module_name, target_name.split(".")[-1]))
                    mark_used(target_name, module_name)
                elif ttype == "external":
                    data["calls"].append((module_name, target))
                elif ttype == "internal_module":
                    data["calls"].append((module_name, target))
                    if "." in target_name:
                        mark_used(target_name, module_name)
                else:
                    btn = target_name.split(".")[-1]
                    if btn in analyzer.func_map or btn in analyzer.class_map:
                        mark_used(btn, module_name)
                    # method call via self./cls./obj. -> record method name too
                    if "." in target_name:
                        mark_used(target_name, module_name)

    # de-duplicate while preserving order
    for key in ("imports", "inheritance", "creates", "calls", "external_imports"):
        seen = set()
        uniq = []
        for item in data[key]:
            if item not in seen:
                seen.add(item)
                uniq.append(item)
        data[key] = uniq

    analyzer.last_analysis_data = data
    analyzer.usage_map = usage_map
    return data
