def find_layer_violations(analyzer, layers=None):
    """
    Detect imports that violate architectural layer boundaries.
    Default layers (top to bottom): cli -> analyzer -> graph
    """
    if layers is None:
        layers = ["cli", "analyzer", "graph"]
        
    violations = []
    if not hasattr(analyzer, "last_analysis_data"): return []
    
    for src, dst in analyzer.last_analysis_data["imports"]:
        src_layer = None
        dst_layer = None
        
        for i, layer in enumerate(layers):
            if f".{layer}" in f".{src}" or f"{layer}." in f"{src}.": src_layer = i
            if f".{layer}" in f".{dst}" or f"{layer}." in f"{dst}.": dst_layer = i
        
        if src_layer is not None and dst_layer is not None:
            # Violation: Lower layer importing from a higher layer
            if dst_layer < src_layer:
                violations.append({
                    "src": src,
                    "dst": dst,
                    "src_layer": layers[src_layer],
                    "dst_layer": layers[dst_layer]
                })
    return violations
