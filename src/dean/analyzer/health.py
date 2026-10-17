from .graph_metrics import find_sccs, calculate_centrality, calculate_max_depth
from .dead_code import find_dead_code

def calculate_audit_score(analyzer):
    """Calculate overall health scores."""
    if not hasattr(analyzer, "last_analysis_data"): return None
    data = analyzer.last_analysis_data
    total_mods = len(analyzer.module_map)
    if total_mods == 0: return None
    
    fan_in = dict.fromkeys(analyzer.module_map, 0)
    fan_out = dict.fromkeys(analyzer.module_map, 0)
    weighted_out = dict.fromkeys(analyzer.module_map, 0)
    
    for src, dst in data["imports"]:
        if analyzer.is_internal(dst):
            fan_out[src] += 1
            fan_in[dst] += 1
            weighted_out[src] += 1
    
    for src, target_name in data["creates"]:
        v = analyzer.class_map.get(target_name)
        mods = v if isinstance(v, (list, tuple, set)) else ([v] if v else [])
        if any(m != src for m in mods): weighted_out[src] += 3

    for src, target_name in data["calls"]:
        vf = analyzer.func_map.get(target_name)
        vc = analyzer.class_map.get(target_name)
        v = vf if vf is not None else vc
        mods = list(v) if isinstance(v, (list, tuple, set)) else ([v] if v else [])
        if any(m != src for m in mods): weighted_out[src] += 2

    centrality = calculate_centrality(analyzer)
    god_modules = []
    for mod, fi in fan_in.items():
        loc = analyzer.loc_map.get(mod, 0)
        fo = fan_out[mod]
        volatility = fo / (fi + fo) if (fi + fo) > 0 else 1
        risk = (fi**2 * loc * (1 + volatility)) * (centrality.get(mod, 0) + 1)
        if risk > 1000:
            god_modules.append({
                "name": mod, "risk": round(risk, 1), "loc": loc, 
                "fan_in": fi, "centrality": round(centrality.get(mod, 0), 2)
            })
    god_modules.sort(key=lambda x: x["risk"], reverse=True)

    instability_scores = []
    for mod in analyzer.module_map:
        fi, fo = fan_in[mod], fan_out[mod]
        instability_scores.append(fo / (fi + fo) if (fi + fo) > 0 else 0)

    sccs = find_sccs(analyzer)
    purity_score = max(0, 100 - (len(sccs) * 25))
    max_depth = calculate_max_depth(analyzer)
    depth_score = max(0, 100 - (max(0, max_depth - 3) * 5))
    dead_code = find_dead_code(analyzer)
    total_elements = sum(len(h["classes"]) + len(h["functions"]) for h in analyzer.hierarchy.values())
    dead_score = (1 - (len(dead_code) / total_elements)) * 100 if total_elements > 0 else 100
    avg_instability = sum(instability_scores) / len(instability_scores) if instability_scores else 0
    coupling_score = (1 - avg_instability) * 100
    final_score = (coupling_score + purity_score + dead_score + depth_score) / 4
    
    ext_count = len(data["external_imports"])
    total_count = len(data["imports"]) + ext_count
    ext_ratio = (ext_count / total_count * 100) if total_count > 0 else 0

    tier = "F"
    if final_score >= 90: tier = "A"
    elif final_score >= 80: tier = "B"
    elif final_score >= 70: tier = "C"
    elif final_score >= 60: tier = "D"

    return {
        "overall": round(final_score, 1), "tier": tier,
        "metrics": {
            "coupling": round(coupling_score, 1), "purity": round(purity_score, 1),
            "dead_code": round(dead_score, 1), "stability": round(depth_score, 1),
            "external_ratio": round(ext_ratio, 1)
        },
        "structural": {
            "god_modules": god_modules[:5], "scc_count": len(sccs),
            "max_depth": max_depth, "weighted_coupling": round(sum(weighted_out.values()) / total_mods, 2)
        }
    }
