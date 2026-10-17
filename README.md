
# DEAN - Dependency Explainer & Architectural Auditor

[![Python](https://img.shields.io/badge/python-3.9%2B-blue)]()
[![License](https://img.shields.io/badge/license-MIT-green)]()
[![Status](https://img.shields.io/badge/status-active-lightgrey)]()
[![Version](https://img.shields.io/badge/version-0.1.1-blue)]()

DEAN is a CLI tool for dependency analysis and architectural auditing in Python projects.
It parses source code using the Python AST to extract structural relationships such as imports, inheritance, object creation, and function calls.

Results can be exported as Mermaid graphs or summarized as structural metrics.

---

## What's New in v0.1.1

Performance and accuracy overhaul. No CLI changes; all five commands work as before.

**Performance**
- Single-pass parsing: each file is read and parsed once, ASTs are reused by the analyzer.
- Index-based resolution: module prefix sets and pre-sorted module lists replace per-import sorting and full-map scans.
- Shared adjacency: SCC, centrality, and depth calculations reuse one cached adjacency structure.
- Iterative graph algorithms: Tarjan SCC and max-depth no longer recurse, so deep dependency chains can't hit `RecursionError`.
- Indexed graph lookups: node and module resolution in graph export is index-based instead of linear scans.
- Reference point (300 modules, 900 imports): analyze ~2.4x faster, audit ~1.4x faster than v0.1.0.

**Accuracy**
- Same-name classes/functions in different modules are all tracked (previously only the last one survived).
- Import aliases resolve before global name lookup, with `__init__` re-exports resolved to the defining module.
- Relative imports (`from . import sibling`, `from .pkg import X`, `level > 1`) are resolved.
- Internal-module matching is exact (`import os` no longer matches `os_utils`).
- Removed reverse fan-out: `import dean` no longer creates edges to every `dean.*` submodule.
- Fixed `import a.b` binding (top-level `a`, not `a.b`), so `a.b.c()` resolves correctly.
- Dotted call/inheritance chains of any depth, `Generic[T]` bases, and `super()` handling.
- Deduplicated edges.

**Fixes**
- Windows consoles using cp949 no longer crash on report output (stdout/stderr switched to UTF-8).

---

## Installation

```bash
uv pip install -e .
```

---

## CLI Overview

```bash
dean -h
```

```
usage: dean [-h] {analyze,audit,impact,deadcode,cycle} ...

DEAN: Dependency Explainer & Architectural Auditor

positional arguments:
  {analyze,audit,impact,deadcode,cycle}
                        Command to execute
    analyze             Generate dependency visualizations (Graph, JSON, Tree)
    audit               Run full architectural health audit & tiering
    impact              Analyze impact of changing a specific file/module
    deadcode            Find unused classes and functions
    cycle               Detect circular dependency chains

options:
  -h, --help            show this help message and exit
```

---

# Analyze - DEAN analyzing itself

Run inside the DEAN project root:

```bash
dean analyze .
```

Example output:

```
╭───────────────────────╮
│ DEAN Project Analyzer │
╰───────────────────────╯
  Analyzing project...
  Building graph...
  Exporting mermaid...

✔ Success! Results saved to dean.md
```

The generated [dean.md](dean.md) will contain a Mermaid graph of DEAN’s internal module relationships.

Optional:

```bash
dean analyze . --full --external --output dean_architecture.md
```

### Graph Elements

Nodes:

- `[Module]`
- `([Class])`
- `{{Function}}` (when `--full` enabled)

Edges:

- `-.->` Import
- `-->` Call
- `--|>` Inheritance
- `==>` Object creation

---

# Audit - Structural report of DEAN

```bash
dean audit .
```

Example:

```
╭───────────────────────╮
│ DEAN Project Analyzer │
╰───────────────────────╯
  Performing full audit...
╭── Architectural Health ──╮         Health Metrics
│                          │  Metric          Value   Delta
│  Tier - A, 92.9%         │  Coupling        71.8%
│                          │  Purity          100%
╰──────────────────────────╯  Dead Code       100.0%
                              Stability       100%
                              External Ratio  50.0%
           Analysis Insights
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┓
┃ Insight                    ┃ Result ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━┩
│ Weighted Coupling Strength │ 4.38   │
│ Dependency Depth (Max)     │ 2      │
│ SCC Clusters (Cycles)      │ 0      │
└────────────────────────────┴────────┘

✔ Architectural layering respected.
```

---

# Impact - Change analysis inside DEAN

Example: checking impact of modifying `dean.analyzer.health`

```bash
dean impact . dean.analyzer.health
```

Example result:

```
╭───────────────────────╮
│ DEAN Project Analyzer │
╰───────────────────────╯

🔍 Impact Analysis: Results for dean.analyzer.health
╭─────── Impact Statistics ────────╮
│   Blast Radius    Ripple Depth   │
│   7.7%            1              │
╰──────────────────────────────────╯
  Downstream Impacts
      (Affected)
┏━━━━━━━━━━━━━━━━━━━━┓
┃ Module             ┃
┡━━━━━━━━━━━━━━━━━━━━┩
│ dean.analyzer.base │
└────────────────────┘
     Upstream Dependencies
          (Required)
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Module                      ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ dean.analyzer.dead_code     │
│ dean.analyzer.graph_metrics │
└─────────────────────────────┘
```

This estimates how a modification to the health analyzer propagates across the DEAN codebase.

---

# Dead Code - Detect unused elements in DEAN

```bash
dean deadcode .
```

```
╭───────────────────────╮
│ DEAN Project Analyzer │
╰───────────────────────╯

💀 Dead Code Report
  ✔ Your codebase is lean. No dead code found!
```

---

# Cycle Detection - Circular imports in DEAN

```bash
dean cycle .
```

```
╭───────────────────────╮
│ DEAN Project Analyzer │
╰───────────────────────╯

♻️ Circular Dependency Report
  ✔ Clear layers detected. No cycles found.
```

---

## Metric Calculations

DEAN calculates architectural health metrics through static structural analysis.
Scoring constants and weights are empirically chosen to reflect relative structural impact.

### 1. Overall Score

The arithmetic mean of the four core metrics: Coupling, Purity, Dead Code, and Stability.

- **Formula:** `(Coupling + Purity + Dead Code + Stability) / 4`

### 2. Coupling

Measures the independence between modules. It is calculated based on the **Instability** of each module. Instability represents how dependent a module is on others.

- **Instability Formula:** `Fan-out / (Fan-in + Fan-out)`
- **Metric Formula:** `(1 - average instability) * 100`
- **Meaning:** A higher score (closer to 100) indicates that modules are more independent, reducing the impact of changes.

### 3. Purity

Indicates the absence of circular dependencies within the code, identified via Tarjan’s SCC algorithm.

- **Formula:** `100 - (Number of Strongly Connected Components (SCC) * 25)` (Minimum 0)
- **Meaning:** 100 points if there are no cycles; deductions occur as more cycle clusters are detected.

### 4. Dead Code

The ratio of elements (classes, functions) that are never called or referenced.

- **Formula:** `(1 - (unreferenced elements / total elements)) * 100`

### 5. Stability

Measures structural stability based on dependency hierarchy depth.

- **Formula:** Starts at 100 points, with a 5-point deduction for every unit of dependency depth exceeding 3.
- **Meaning:** Deep dependency chains increase structural fragility and change impact.

### 6. Additional Metrics

- **External Ratio:** The percentage of imports that are external libraries (excluding the standard library).
- **Weighted Coupling:** An average interaction strength reflecting not just imports, but also object creation (weight: 3) and function calls (weight: 2).
- **God Module Risk:** Detects modules with excessive responsibility based on `(Fan-in^2 * LOC * Volatility) * Centrality`. A heuristic indicator for modules that accumulate excessive responsibility.

---

## Design Notes

- Static analysis using Python AST (single parse per file, trees reused across passes)
- No runtime execution required
- Dynamic imports may not always be resolved
- Designed for standard Python package layouts
- Graph algorithms (SCC, max depth) are iterative, safe for deep dependency chains

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit changes
4. Open a Pull Request

---

## Author

[jake1104](https://github.com/jake1104)

---

## License

This project is licensed under the MIT License.

See the LICENSE file for details.
