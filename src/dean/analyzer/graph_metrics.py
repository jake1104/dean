def _build_adj(analyzer):
    # Cache per analysis run: health calls find_sccs + centrality + max_depth,
    # each needing the same adjacency. Rebuild only when imports change.
    imports = analyzer.last_analysis_data["imports"]
    key = id(imports)
    cached = getattr(analyzer, "_adj_cache", None)
    if cached and cached[0] == key:
        return cached[1]
    adj = {}
    module_set = set(analyzer.module_map.keys())
    for src, dst in imports:
        if dst in module_set:
            adj.setdefault(src, set()).add(dst)
        else:
            # dst may be a submodule/prefix of a known module
            for mod in analyzer.module_map:
                if dst == mod or dst.startswith(mod + ".") or mod.startswith(dst + "."):
                    adj.setdefault(src, set()).add(dst)
                    break
    analyzer._adj_cache = (key, adj)
    return adj

def find_sccs(analyzer):
    """
    Find Strongly Connected Components (SCCs) using Tarjan's algorithm.
    """
    if not hasattr(analyzer, "last_analysis_data"): return []

    adj = _build_adj(analyzer)

    # Iterative Tarjan: recursion depth equals longest dependency chain,
    # which exceeds Python's default limit on large projects.
    index = 0
    stack = []
    on_stack = set()
    indices = {}
    lowlink = {}
    sccs = []

    for root in analyzer.module_map:
        if root in indices:
            continue
        work = [(root, iter(sorted(adj.get(root, []))))]
        indices[root] = lowlink[root] = index
        index += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in indices:
                    indices[w] = lowlink[w] = index
                    index += 1
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, iter(sorted(adj.get(w, [])))))
                    advanced = True
                    break
                elif w in on_stack:
                    lowlink[v] = min(lowlink[v], indices[w])
            if advanced:
                continue
            work.pop()
            if work:
                u = work[-1][0]
                lowlink[u] = min(lowlink[u], lowlink[v])
            if lowlink[v] == indices[v]:
                scc = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    scc.append(w)
                    if w == v:
                        break
                if len(scc) > 1:
                    sccs.append(scc)
    return sccs

def calculate_centrality(analyzer):
    """Calculate simplified Betweenness Centrality."""
    if not hasattr(analyzer, "last_analysis_data"): return {}
    from collections import deque

    adj = _build_adj(analyzer)
    
    nodes = list(analyzer.module_map.keys())
    centrality = dict.fromkeys(nodes, 0.0)
    
    for s in nodes:
        stack = []
        P = {n: [] for n in nodes}
        sigma = dict.fromkeys(nodes, 0)
        sigma[s] = 1
        d = dict.fromkeys(nodes, -1)
        d[s] = 0
        queue = deque([s])
        
        while queue:
            v = queue.popleft()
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
    """Calculate max dependency depth (iterative: no recursion limit)."""
    if not hasattr(analyzer, "last_analysis_data"): return 0
    adj = _build_adj(analyzer)

    memo = {}
    for root in analyzer.module_map:
        if root in memo:
            continue
        visiting = {root}
        stack = [(root, iter(sorted(adj.get(root, []))))]
        while stack:
            node, it = stack[-1]
            descended = False
            for w in it:
                if w == node or w in memo or w in visiting:
                    continue
                visiting.add(w)
                stack.append((w, iter(sorted(adj.get(w, [])))))
                descended = True
                break
            if descended:
                continue
            max_d = 0
            for w in adj.get(node, []):
                if w == node or (w in visiting and w not in memo):
                    continue
                max_d = max(max_d, 1 + memo.get(w, 0))
            memo[node] = max_d
            visiting.discard(node)
            stack.pop()
    return max(memo.values()) if memo else 0
