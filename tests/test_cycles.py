"""Graph metrics: iterative Tarjan SCC correctness."""
import tempfile, pathlib


def analyze(files: dict):
    tmp = tempfile.TemporaryDirectory()
    p = pathlib.Path(tmp.name)
    for rel, content in files.items():
        fp = p / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    from dean.analyzer import PythonProjectAnalyzer
    an = PythonProjectAnalyzer(str(tmp.name))
    an.analyze()
    return tmp, an


def test_cycle_detected():
    tmp, an = analyze({
        "a.py": "import b\n",
        "b.py": "import a\n",
        "c.py": "import a\n",
    })
    try:
        sccs = an.find_cycles()
        assert any(set(s) == {"a", "b"} for s in sccs), sccs
    finally:
        tmp.cleanup()


def test_no_false_cycle():
    tmp, an = analyze({
        "a.py": "import b\n",
        "b.py": "import c\n",
        "c.py": "x = 1\n",
    })
    try:
        assert an.find_cycles() == []
    finally:
        tmp.cleanup()


def test_long_chain_no_recursion_error():
    files = {f"m{i}.py": f"import m{i+1}\n" for i in range(1500)}
    files["m1500.py"] = "x = 1\n"
    tmp, an = analyze(files)
    try:
        assert an.find_cycles() == []
        from dean.analyzer.graph_metrics import calculate_max_depth
        assert calculate_max_depth(an) == 1500
    finally:
        tmp.cleanup()
