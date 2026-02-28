def is_internal(analyzer, name):
    if not name: return False
    base = name.split(".")[0]
    return any(mod.startswith(base) for mod in analyzer.module_map)

def resolve_name(analyzer, current_module, identifier):
    parts = identifier.split('.')
    base_id = parts[0]
    if base_id in ("self", "cls"):
        return current_module, "internal_module"
    if base_id in analyzer.class_map:
        return analyzer.class_map[base_id], "internal_class"
    if base_id in analyzer.func_map:
        return analyzer.func_map[base_id], "internal_func"
    if current_module in analyzer.import_map and base_id in analyzer.import_map[current_module]:
        source = analyzer.import_map[current_module][base_id]
        full_source = ".".join([source] + parts[1:])
        if not is_internal(analyzer, full_source) or not analyzer.internal_only:
            return full_source, "external"
        return full_source, "internal_module"
    for mod in analyzer.module_map:
        if mod == base_id or mod.endswith(f".{base_id}"):
            return mod, "internal_module"
    if current_module in analyzer.star_imports:
        for source in analyzer.star_imports[current_module]:
            if not is_internal(analyzer, source) or not analyzer.internal_only:
                return source, "external"
    return None, None
