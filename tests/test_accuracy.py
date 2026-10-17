"""Accuracy regression tests for DEAN resolver/scanner fixes."""
import types


def make_analyzer(modules, imports=None, classes=None, funcs=None):
    a = types.SimpleNamespace()
    a.module_map = {m: f"/fake/{m}.py" for m in modules}
    a.import_map = imports or {m: {} for m in modules}
    a.class_map = classes or {}
    a.func_map = funcs or {}
    a.internal_only = True
    a.star_imports = {m: [] for m in modules}
    # bind real methods
    from dean.analyzer.resolver import is_internal, resolve_name
    a.is_internal = lambda name: is_internal(a, name)
    a._resolve_name = lambda mod, ident: resolve_name(a, mod, ident)
    return a


def test_is_internal_exact_match():
    from dean.analyzer.resolver import is_internal
    a = make_analyzer(["os_utils", "myapp.core"])
    # 'os' must NOT match 'os_utils'
    assert is_internal(a, "os") is False
    assert is_internal(a, "os.path") is False
    assert is_internal(a, "os_utils") is True
    assert is_internal(a, "os_utils.helper") is True
    assert is_internal(a, "myapp.core") is True


def test_import_alias_priority_over_global_name():
    # mod_a defines Foo, mod_b does `from mod_a import Foo`, mod_c also defines Foo
    # resolving 'Foo' inside mod_b must give mod_a (via import), not mod_c
    a = make_analyzer(
        ["mod_a", "mod_b", "mod_c"],
        imports={"mod_b": {"Foo": "mod_a.Foo"}},
        classes={"Foo": "mod_c"},  # collision: last-wins currently points to mod_c
    )
    from dean.analyzer.resolver import resolve_name
    target, kind = resolve_name(a, "mod_b", "Foo")
    assert target == "mod_a.Foo", f"got {target}"
    assert kind == "internal_module"


def test_class_collision_keeps_all():
    # After fix, class_map should map name -> list (or both modules findable)
    from dean.analyzer import PythonProjectAnalyzer
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td)
        (p / "a.py").write_text("class Foo:\n    pass\n")
        (p / "b.py").write_text("class Foo:\n    pass\n")
        an = PythonProjectAnalyzer(td)
        v = an.class_map.get("Foo")
        if isinstance(v, list):
            assert len(v) == 2
        elif isinstance(v, set):
            assert len(v) == 2
        elif isinstance(v, dict):
            assert len(v) == 2
        else:
            # current buggy behaviour: single string -> fail to signal collision loss
            assert False, f"class_map collision lost: Foo -> {v!r}"
