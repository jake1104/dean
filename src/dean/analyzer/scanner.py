import ast
import logging

logger = logging.getLogger("dean")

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
    for module_name, file in analyzer.module_map.items():
        try:
            content = file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(content)
        except Exception as e:
            logger.error(f"Error parsing {file}: {e}")
            continue

        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                full_names = []
                if isinstance(node, ast.Import):
                    full_names = [n.name for n in node.names]
                else:
                    base_mod = node.module or ""
                    if node.level > 0:
                        parts = module_name.split(".")
                        parent_parts = parts[:-node.level]
                        if base_mod:
                            full_names = [".".join(parent_parts + [base_mod])]
                        else:
                            full_names = [".".join(parent_parts)]

                for name in full_names:
                    if not name: continue
                    internal_target = False
                    if analyzer.is_internal(name):
                        internal_target = True
                    else:
                        for internal in analyzer.module_map:
                            if name == internal or name.startswith(internal + "."):
                                internal_target = True
                                break
                    if not internal_target:
                        data["external_imports"].append((module_name, name))
                        if analyzer.internal_only: continue
                    if name in analyzer.stdlib or name == "builtins": continue
                    
                    matched = False
                    # PRIORITIZE SPECIFICITY
                    sorted_modules = sorted(analyzer.module_map.keys(), key=len, reverse=True)
                    for internal in sorted_modules:
                        if name == internal or name.startswith(internal + "."):
                            data["imports"].append((module_name, internal))
                            matched = True
                            break
                        if internal.startswith(name + "."):
                            data["imports"].append((module_name, internal))
                            matched = True
                            break
                    if not matched:
                        target, ttype = analyzer._resolve_name(module_name, name)
                        if target and target in analyzer.module_map:
                            data["imports"].append((module_name, target))
                            if isinstance(node, ast.ImportFrom):
                                for n in node.names:
                                    usage_map.setdefault(n.name, []).append(module_name)

            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    target_name = None
                    if isinstance(base, ast.Name): target_name = base.id
                    elif isinstance(base, ast.Attribute):
                        if isinstance(base.value, ast.Name): target_name = f"{base.value.id}.{base.attr}"
                        else: target_name = base.attr
                    if target_name:
                        target, _ = analyzer._resolve_name(module_name, target_name)
                        if target:
                            if "." in target_name:
                                target_id = target_name.split('.')[-1]
                                data["inheritance"].append((target, target_id))
                            else:
                                data["inheritance"].append((target, target_name))
                            usage_map.setdefault(target_name.split('.')[-1], []).append(module_name)

            if isinstance(node, ast.Call):
                target_name = None
                if isinstance(node.func, ast.Name): target_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name): target_name = f"{node.func.value.id}.{node.func.attr}"
                    else: target_name = node.func.attr
                if target_name:
                    target, ttype = analyzer._resolve_name(module_name, target_name)
                    if ttype == "internal_class":
                        data["creates"].append((module_name, target_name.split('.')[-1]))
                        usage_map.setdefault(target_name.split('.')[-1], []).append(module_name)
                    elif ttype == "internal_func" and analyzer.full_graph:
                        data["calls"].append((module_name, target_name.split('.')[-1]))
                        usage_map.setdefault(target_name.split('.')[-1], []).append(module_name)
                    elif ttype == "external":
                        data["calls"].append((module_name, target))
                    elif ttype == "internal_module":
                        data["calls"].append((module_name, target))
                        if "." in target_name:
                            usage_map.setdefault(target_name.split('.')[-1], []).append(module_name)
                    else:
                        btn = target_name.split('.')[-1]
                        if btn in analyzer.func_map or btn in analyzer.class_map:
                            usage_map.setdefault(btn, []).append(module_name)

    analyzer.last_analysis_data = data
    analyzer.usage_map = usage_map
    return data
