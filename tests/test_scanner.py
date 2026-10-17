"""Scanner regression: reverse edge, relative import, dotted chains, single-parse."""
import tempfile, pathlib


def make_project(files: dict):
    tmp = tempfile.TemporaryDirectory()
    p = pathlib.Path(tmp.name)
    for rel, content in files.items():
        fp = p / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    return tmp, p


def analyze(path, **kw):
    from dean.analyzer import PythonProjectAnalyzer
    an = PythonProjectAnalyzer(str(path), **kw)
    data = an.analyze()
    return an, data


def test_no_reverse_fanout():
    tmp, p = make_project({
        "dean/__init__.py": "",
        "dean/a.py": "x = 1\n",
        "dean/b.py": "y = 2\n",
        "main.py": "import dean\n",
    })
    try:
        an, data = analyze(p)
        imports = [dst for src, dst in data["imports"] if src == "main"]
        # must not fan out to every submodule
        assert imports == [] or set(imports) <= {"dean"}, f"reverse fanout: {imports}"
    finally:
        tmp.cleanup()


def test_relative_import():
    tmp, p = make_project({
        "pkg/__init__.py": "",
        "pkg/a.py": "VALUE = 1\n",
        "pkg/b.py": "from . import a\nfrom .a import VALUE\n",
    })
    try:
        an, data = analyze(p)
        pairs = set(data["imports"])
        assert ("pkg.b", "pkg.a") in pairs, f"missing relative edge: {pairs}"
    finally:
        tmp.cleanup()


def test_dotted_call_chain():
    tmp, p = make_project({
        "pkg/__init__.py": "",
        "pkg/mod.py": "def foo():\n    pass\n",
        "main.py": "import pkg.mod\npkg.mod.foo()\n",
    })
    try:
        an, data = analyze(p, full_graph=True)
        # internal_func records bare name by convention: ("main", "foo")
        assert ("main", "foo") in data["calls"], data["calls"]
        # and it must NOT be misresolved as external
        assert not any(d == "pkg.mod.mod.foo" for _, d in data["calls"])
    finally:
        tmp.cleanup()


def test_single_parse_cache():
    tmp, p = make_project({"a.py": "X = 1\n", "b.py": "import a\n"})
    try:
        an, data = analyze(p)
        assert hasattr(an, "_trees") and "a" in an._trees and "b" in an._trees
    finally:
        tmp.cleanup()


def test_inheritance_subscript():
    tmp, p = make_project({
        "a.py": "from typing import Generic\nfrom typing import TypeVar\nT = TypeVar('T')\nclass Base(Generic[T]):\n    pass\n",
        "b.py": "from a import Base\nclass Child(Base):\n    pass\n",
    })
    try:
        an, data = analyze(p)
        # Child -> Base inheritance must be found (Generic[T] unwrapped, no crash)
        assert any(dst == "Base" for _, dst in data["inheritance"]), data["inheritance"]
    finally:
        tmp.cleanup()
