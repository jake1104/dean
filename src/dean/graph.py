class ProjectGraph:
    """
    Generates a Mermaid dependency graph from project analysis data.
    
    Supports:
    - Nested subgraphs for module hierarchy
    - Color-coded styles for different node types
    - Distinct arrow types for different relationships
    - Depth-limited graph building
    """
    def __init__(self, depth=None):
        """
        Initialize the graph generator.
        
        Args:
            depth (int, optional): Maximum depth for graph traversal.
        """
        self.nodes = {}  # {node_id: {"label": label, "type": type, "module": module}}
        self.edges = []  # (src, dst, rel)
        self.depth_limit = depth

    def build(self, data):
        """
        Build the graph structure from analysis data.
        
        Args:
            data (dict): The output from PythonProjectAnalyzer.analyze().
        """
        hierarchy = data.get("hierarchy", {})
        self.nodes = {}
        self.edges = []
        if hasattr(self, "_label_index"):
            delattr(self, "_label_index")
        if hasattr(self, "_mod_index"):
            delattr(self, "_mod_index")
        all_possible_edges = []
        all_possible_edges.extend([(s, d, "imports") for s, d in data["imports"]])
        all_possible_edges.extend([(s, d, "inherits") for s, d in data["inheritance"]])
        all_possible_edges.extend([(s, d, "creates") for s, d in data["creates"]])
        all_possible_edges.extend([(s, d, "calls") for s, d in data["calls"]])

        if self.depth_limit is not None:
            self._build_depth_limited(all_possible_edges, data["files"], hierarchy)
        else:
            self.edges = all_possible_edges
            for mod, content in hierarchy.items():
                self._add_node(mod, "module", mod)
                for cls in content["classes"]:
                    self._add_node(cls, "class", mod)
                for func in content["functions"]:
                    self._add_node(func, "function", mod)

    def _add_node(self, name, ntype, module):
        """Safely add a node to the graph and return its unique ID."""
        safe_id = self._safe_id(name if ntype == "module" else f"{module}_{name}")
        if safe_id not in self.nodes:
            self.nodes[safe_id] = {"label": name, "type": ntype, "module": module}
            if hasattr(self, "_label_index"):
                delattr(self, "_label_index")
        return safe_id

    def _mod_lookup(self, hierarchy):
        if not hasattr(self, "_mod_index") or self._mod_hier is not hierarchy:
            idx = {}
            for mod, content in hierarchy.items():
                for c in content.get("classes", []):
                    idx.setdefault(c, []).append((mod, "class"))
                for fn in content.get("functions", []):
                    idx.setdefault(fn, []).append((mod, "function"))
            self._mod_index = idx
            self._mod_hier = hierarchy
        return self._mod_index

    def _build_depth_limited(self, all_edges, root_nodes, hierarchy):
        """Perform a breadth-first search to build a depth-limited graph."""
        from collections import defaultdict
        adj = defaultdict(list)
        for s, d, r in all_edges:
            adj[s].append((d, r))
        visited = set(root_nodes)
        frontier = set(root_nodes)
        current_depth = 0
        lookup = self._mod_lookup(hierarchy)
        while frontier and current_depth < self.depth_limit:
            next_frontier = set()
            for s in frontier:
                for d, r in adj.get(s, []):
                    mod_s = s if s in hierarchy else (lookup.get(s, [(None, None)])[0][0] or "external")
                    info_d = lookup.get(d)
                    mod_d = d if d in hierarchy else (info_d[0][0] if info_d else "external")
                    type_s = "module" if s in hierarchy else (lookup.get(s, [(None, "external")])[0][1])
                    type_d = "module" if d in hierarchy else (info_d[0][1] if info_d else "external")
                    self._add_node(s, type_s, mod_s)
                    self._add_node(d, type_d, mod_d)
                    self.edges.append((s, d, r))
                    if d not in visited:
                        next_frontier.add(d)
            visited.update(next_frontier)
            frontier = next_frontier
            current_depth += 1

    def _safe_id(self, name):
        """Convert a string into a safe Mermaid node/subgraph ID."""
        safe = name.replace(".", "_").replace("-", "_")
        safe = "".join(c for c in safe if c.isalnum() or c == "_")
        return f"N_{safe}"

    def to_mermaid(self, direction="TD"):
        """
        Generate the Mermaid graph as a string.
        """
        if not self.nodes and not self.edges:
            return "No data to display."

        lines = [
            "```mermaid",
            f"graph {direction}",
            "",
            "    %% Style Definitions",
            "    classDef modStyle fill:#f9f9f9,stroke:#333,stroke-width:2px",
            "    classDef clsStyle fill:#e1f5fe,stroke:#01579b,stroke-width:2px",
            "    classDef funcStyle fill:#f1f8e9,stroke:#33691e,stroke-width:1px,stroke-dasharray: 5 5",
            "    classDef extStyle fill:#fff3e0,stroke:#e65100,stroke-width:1px",
            ""
        ]

        style_assignments = {"modStyle": [], "clsStyle": [], "funcStyle": [], "extStyle": []}
        
        tree = {}
        for nid, info in self.nodes.items():
            mod = info["module"]
            if mod == "external":
                style_assignments["extStyle"].append(nid)
                continue
            
            if info["type"] == "class": style_assignments["clsStyle"].append(nid)
            elif info["type"] == "function": style_assignments["funcStyle"].append(nid)
            elif info["type"] == "module": style_assignments["modStyle"].append(nid)

            parts = mod.split(".")
            curr = tree
            for part in parts:
                if part not in curr:
                    curr[part] = {"_nodes": [], "_sub": {}}
                curr = curr[part]["_sub"]
            
            curr = tree
            for part in parts:
                parent = curr[part]
                curr = parent["_sub"]
            parent["_nodes"].append((nid, info))

        def render_tree(t, depth=2, prefix=""):
            for name, content in sorted(t.items()):
                full_name = f"{prefix}.{name}" if prefix else name
                indent = "    " * depth
                sg_id = f"SG_{self._safe_id(full_name)}"
                lines.append(f'{indent}subgraph {sg_id} ["{name}"]')
                
                for nid, info in sorted(content["_nodes"], key=lambda x: x[1]["type"]):
                    node_indent = "    " * (depth + 1)
                    label = info["label"]
                    if info["type"] == "class":
                        lines.append(f'{node_indent}{nid}(["{label}"])')
                    elif info["type"] == "function":
                        lines.append(f'{node_indent}{nid}{{"{label}"}}')
                    elif info["type"] == "module":
                        lines.append(f'{node_indent}{nid}["[{label}]"]')
                    else:
                        lines.append(f'{node_indent}{nid}["{label}"]')
                
                render_tree(content["_sub"], depth + 1, full_name)
                lines.append(f"{indent}end")

        render_tree(tree)

        external_nodes = [nid for nid, info in self.nodes.items() if info["module"] == "external"]
        if external_nodes:
            lines.append("    subgraph SG_external [External]")
            for nid in external_nodes:
                info = self.nodes[nid]
                lines.append(f'        {nid}["{info["label"]}"]')
            lines.append("    end")

        lines.append("")
        lines.append("    %% Relationships")
        unique_edges = set()
        for src, dst, rel in self.edges:
            src_id = self._find_best_node_id(src)
            dst_id = self._find_best_node_id(dst)
            if src_id and dst_id and src_id != dst_id:
                edge = (src_id, dst_id, rel)
                if edge in unique_edges: continue
                unique_edges.add(edge)

                if rel == "inherits":
                    lines.append(f"    {src_id} --|> {dst_id}")
                elif rel == "imports":
                    lines.append(f"    {src_id} -.->|imports| {dst_id}")
                elif rel == "creates":
                    lines.append(f"    {src_id} ==>|creates| {dst_id}")
                else:
                    lines.append(f"    {src_id} -->|{rel}| {dst_id}")

        lines.append("")
        lines.append("    %% Style Assignments")
        for style, nids in style_assignments.items():
            if nids:
                lines.append(f"    class {','.join(nids)} {style}")

        lines.append("```")
        return "\n".join(lines)

    def to_json(self):
        """Export raw analysis data as a JSON string."""
        import json
        return json.dumps({
            "nodes": self.nodes,
            "edges": [{"source": s, "target": d, "relation": r} for s, d, r in self.edges]
        }, indent=4)

    def to_text(self):
        """Export as a clean, indented ASCII tree view."""
        tree = {}
        for nid, info in self.nodes.items():
            mod = info["module"]
            if mod == "external": continue
            parts = mod.split(".")
            curr = tree
            for p in parts:
                if p not in curr: curr[p] = {"@nodes": [], "@sub": {}}
                parent = curr[p]
                curr = curr[p]["@sub"]
            parent["@nodes"].append(info)

        lines = ["Project Structure Tree:", "======================="]
        def render_txt(t, depth=0):
            for name, content in sorted(t.items()):
                indent = "  " * depth
                lines.append(f"{indent}📦 {name}")
                for node in sorted(content["@nodes"], key=lambda x: x["type"]):
                    node_indent = "  " * (depth + 1)
                    icon = "🏛️" if node["type"] == "class" else "λ" if node["type"] == "function" else "📄"
                    lines.append(f"{node_indent}{icon} {node['label']} ({node['type']})")
                render_txt(content["@sub"], depth + 1)
        render_txt(tree)
        
        if self.edges:
            lines.append("\nRelationships:")
            lines.append("--------------")
            for s, d, r in sorted(self.edges):
                lines.append(f"{s} --[{r}]--> {d}")
        
        return "\n".join(lines)

    def to_dot(self):
        """Export as Graphviz DOT format."""
        lines = ["digraph G {", "    node [fontname=\"Helvetica\",fontsize=11];", "    edge [fontname=\"Helvetica\",fontsize=9];", "    rankdir=LR;", "    compound=true;", ""]
        
        # We'll use a simplified DOT without full subgraphs for better compatibility
        for nid, info in self.nodes.items():
            color = "#f9f9f9" if info["type"] == "module" else "#e1f5fe" if info["type"] == "class" else "#f1f8e9"
            if info["module"] == "external": color = "#fff3e0"
            shape = "box" if info["type"] == "module" else "ellipse"
            lines.append(f'    {nid} [label="{info["label"]}", style=filled, fillcolor="{color}", shape="{shape}"];')
        
        lines.append("")
        for s, d, r in self.edges:
            src_id = self._find_best_node_id(s)
            dst_id = self._find_best_node_id(d)
            if src_id and dst_id:
                style = "dashed" if r == "imports" else "bold" if r == "creates" else "solid"
                lines.append(f'    {src_id} -> {dst_id} [label="{r}", style="{style}"];')
                
        lines.append("}")
        return "\n".join(lines)

    def _find_best_node_id(self, name):
        """Find the best node ID for a given name, prioritizing module nodes."""
        # Lazy label index: O(E*N) -> O(E)
        if not hasattr(self, "_label_index"):
            idx = {}
            for nid, info in self.nodes.items():
                idx.setdefault(info["label"], []).append((nid, info))
            # sort once: modules first
            for label, lst in idx.items():
                lst.sort(key=lambda x: 0 if x[1]["type"] == "module" else 1)
            self._label_index = idx
        lst = self._label_index.get(name)
        if not lst: return None
        return lst[0][0]

