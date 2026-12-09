"""Validate numpydoc sections on the public API of ifp (needs numpydoc).

Every public class, function, method and property must pass numpydoc's own
checks (no per-class ignores) and must have a ``Raises`` section. A callable
that cannot raise says so with ``None``. Run it on the lowest supported Python
(3.11) and on the newest: the result must be the same.
"""
import importlib
import inspect
import pkgutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from numpydoc.validate import validate  # noqa: E402

import ifp  # noqa: E402

# Extended summary / See Also are optional in this project.
IGNORE = {"ES01", "SA01", "GL01", "GL02", "GL03"}


def resolve(dotted):
    parts = dotted.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        for p in parts[i:]:
            obj = getattr(obj, p)
        return obj
    raise ImportError(dotted)


def has_raises_section(obj):
    """True when the docstring of the target has a numpydoc ``Raises`` section."""
    if isinstance(obj, property):
        obj = obj.fget
    if isinstance(obj, (classmethod, staticmethod)):
        obj = obj.__func__
    return "Raises\n------" in (inspect.getdoc(obj) or "")


def public_members(cls):
    for n, o in vars(cls).items():
        if n.startswith("_"):
            continue
        if isinstance(o, (property, classmethod, staticmethod)) or inspect.isfunction(o):
            yield n


def main() -> int:
    targets = []
    for mi in pkgutil.iter_modules(ifp.__path__):
        if mi.name.startswith("_"):
            continue
        m = importlib.import_module("ifp." + mi.name)
        for n, o in vars(m).items():
            if n.startswith("_") or getattr(o, "__module__", None) != m.__name__:
                continue
            if inspect.isclass(o):
                targets.append("ifp.%s.%s" % (mi.name, n))
                for mn in public_members(o):
                    targets.append("ifp.%s.%s.%s" % (mi.name, n, mn))
            elif inspect.isfunction(o):
                targets.append("ifp.%s.%s" % (mi.name, n))
    bad = 0
    for t in sorted(set(targets)):
        obj = resolve(t)
        for code, msg in validate(t)["errors"]:
            if code not in IGNORE:
                print(t, code, msg)
                bad += 1
        if not has_raises_section(obj):
            print(t, "RT00", "the docstring has no Raises section")
            bad += 1
    print("TARGETS", len(set(targets)), "ERRORS", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
