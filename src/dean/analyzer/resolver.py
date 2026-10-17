def is_internal(analyzer, name):
    if not name: return False
    for mod in analyzer.module_map:
        if name == mod or name.startswith(mod + ".") or mod.startswith(name + "."):
            return True
    return False

def _candidates(mapping, name):
    v = mapping.get(name)
    if v is None: return []
    if isinstance(v, (list, tuple, set)):
        return sorted(v)
    return [v]

def _pick_candidate(cands, analyzer, current_module):
    if not cands: return None
    if len(cands) == 1: return cands[0]
    # Prefer a candidate explicitly imported by current module
    imports = analyzer.import_map.get(current_module, {})
    imported_sources = set(imports.values())
    for c in cands:
        for src in imported_sources:
            if src == c or src.startswith(c + ".") or c.startswith(src + "."):
                return c
    return sorted(cands)[0]

def resolve_name(analyzer, current_module, identifier):
    parts = identifier.split('.')
    base_id = parts[0]
    if base_id in ("self", "cls"):
        return current_module, "internal_module"
    # 1. Local import alias wins over global bare-name maps (fixes priority inversion)
    if current_module in analyzer.import_map and base_id in analyzer.import_map[current_module]:
        source = analyzer.import_map[current_module][base_id]
        full_source = ".".join([source] + parts[1:])
        # If the imported symbol is a known class/func, report its defining
        # module so callers can classify creates/calls (handles __init__ re-export:
        # `from dean.analyzer import PythonProjectAnalyzer` -> dean.analyzer.base).
        symbol = full_source.split(".")[-1] if "." in full_source else base_id
        parent = full_source.rsplit(".", 1)[0] if "." in full_source else full_source
        for mapping, kind in ((analyzer.class_map, "internal_class"),
                              (analyzer.func_map, "internal_func")):
            if symbol in mapping:
                cands = _candidates(mapping, symbol)
                # prefer candidate related to the import source (re-export chain)
                for c in cands:
                    if parent == c or parent.startswith(c + ".") or c.startswith(parent + ".") or c == full_source:
                        return c, kind
                # unrelated collision: the explicit import wins as written
                break
        if not is_internal(analyzer, full_source) or not analyzer.internal_only:
            return full_source, "external"
        return full_source, "internal_module"
    # 2. Global class / func maps (now multi-valued)
    if base_id in analyzer.class_map:
        cands = _candidates(analyzer.class_map, base_id)
        pick = _pick_candidate(cands, analyzer, current_module)
        if pick:
            # return defining module; caller appends attribute for full path
            return pick, "internal_class"
    if base_id in analyzer.func_map:
        cands = _candidates(analyzer.func_map, base_id)
        pick = _pick_candidate(cands, analyzer, current_module)
        if pick:
            return pick, "internal_func"
    for mod in analyzer.module_map:
        if mod == base_id or mod.endswith(f".{base_id}"):
            return mod, "internal_module"
    if current_module in analyzer.star_imports:
        for source in analyzer.star_imports[current_module]:
            if not is_internal(analyzer, source) or not analyzer.internal_only:
                return source, "external"
    return None, None
