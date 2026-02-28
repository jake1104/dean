def find_sccs(analyzer):
    """
    Find Strongly Connected Components (SCCs) using Tarjan's algorithm.
    """
    if not hasattr(analyzer, "last_analysis_data"): return []
    
    adj = {}
    for src, dst in analyzer.last_analysis_data["imports"]:
        if analyzer.is_internal(dst):
            adj.setdefault(src, set()).add(dst)
    
    index = 0
    stack = []
    on_stack = set()
    indices = {}
    lowlink = {}
    sccs = []

    def strongconnect(v):
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)

        for w in adj.get(v, []):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            scc = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc.append(w)
                if w == v: break
            if len(scc) > 1:
                sccs.append(scc)

    for mod in analyzer.module_map:
        if mod not in indices:
            strongconnect(mod)
    return sccs

def calculate_centrality(analyzer):
    """Calculate simplified Betweenness Centrality."""
    if not hasattr(analyzer, "last_analysis_data"): return {}
    
    adj = {}
    for src, dst in analyzer.last_analysis_data["imports"]:
        if analyzer.is_internal(dst):
            adj.setdefault(src, set()).add(dst)
    
    nodes = list(analyzer.module_map.keys())
    centrality = dict.fromkeys(nodes, 0.0)
    
    for s in nodes:
        stack = []
        P = {n: [] for n in nodes}
        sigma = dict.fromkeys(nodes, 0)
        sigma[s] = 1
        d = dict.fromkeys(nodes, -1)
        d[s] = 0
        queue = [s]
        
        while queue:
            v = queue.pop(0)
            stack.append(v)
            for w in adj.get(v, []):
                if d[w] < 0:
                    queue.append(w)
                    d[w] = d[v] + 1
                if d[w] == d[v] + 1:
                    sigma[w] += sigma[v]
                    P[w].append(v)
        
        delta = dict.fromkeys(nodes, 0)
        while stack:
            w = stack.pop()
            for v in P[w]:
                delta[v] += (sigma[v] / sigma[w]) * (1 + delta[w])
            if w != s:
                centrality[w] += delta[w]
    return centrality

def calculate_max_depth(analyzer):
    """Calculate max dependency depth."""
    if not hasattr(analyzer, "last_analysis_data"): return 0
    adj = {}
    for src, dst in analyzer.last_analysis_data["imports"]:
        if analyzer.is_internal(dst):
            adj.setdefault(src, set()).add(dst)
    
    memo = {}
    visiting = set()
    def get_depth(u):
        if u in memo: return memo[u]
        if u in visiting: return 0
        visiting.add(u)
        max_d = 0
        for v in adj.get(u, []):
            if v != u: max_d = max(max_d, 1 + get_depth(v))
        visiting.remove(u)
        memo[u] = max_d
        return max_d
    return max(get_depth(m) for m in analyzer.module_map) if analyzer.module_map else 0
