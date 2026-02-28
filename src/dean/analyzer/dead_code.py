def find_dead_code(analyzer):
    """Identify unused functions and classes."""
    dead = []
    entry_points = {"main", "app", "handler", "run_audit", "run_analyze", "run_impact", "run_deadcode", "run_cycle"}
    for mod, content in analyzer.hierarchy.items():
        for cls in content["classes"]:
            if cls.startswith("__") and cls.endswith("__"): continue
            if cls in entry_points: continue
            if cls not in analyzer.usage_map:
                dead.append({"name": cls, "type": "class", "module": mod})
        for func in content["functions"]:
            if func.startswith("__") and func.endswith("__"): continue
            if func in entry_points: continue
            if func not in analyzer.usage_map:
                dead.append({"name": func, "type": "function", "module": mod})
    return dead
