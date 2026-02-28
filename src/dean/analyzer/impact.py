def find_impact(analyzer, target_name):
    """
    Comprehensive Impact Analysis:
    - Downstream (Affected)
    - Upstream (Dependencies)
    - Ripple Depth
    - Blast Radius (%)
    """
    if not hasattr(analyzer, "last_analysis_data"): return None
    data = analyzer.last_analysis_data
    
    adj = {}
    rev_adj = {}
    for src, dst in data["imports"]:
        if analyzer.is_internal(dst):
            # src depends on dst
            adj.setdefault(src, set()).add(dst)
            rev_adj.setdefault(dst, set()).add(src)
    
    # 1. Downstream (BFS)
    downstream = set()
    queue = [target_name]
    depths = {target_name: 0}
    
    while queue:
        curr = queue.pop(0)
        for neighbor in rev_adj.get(curr, []):
            if neighbor not in downstream and neighbor != target_name:
                downstream.add(neighbor)
                depths[neighbor] = depths[curr] + 1
                queue.append(neighbor)
    
    # 2. Upstream
    upstream = adj.get(target_name, set())
    
    # 3. Stats
    total_mods = len(analyzer.module_map)
    blast_radius = (len(downstream) / total_mods * 100) if total_mods > 0 else 0
    ripple_depth = max(depths.values()) if depths else 0
    
    return {
        "target": target_name,
        "downstream": sorted(list(downstream)),
        "upstream": sorted(list(upstream)),
        "blast_radius": round(blast_radius, 1),
        "ripple_depth": ripple_depth
    }
