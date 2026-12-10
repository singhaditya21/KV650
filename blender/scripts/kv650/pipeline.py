"""Build the scene from the part scripts and check it before export."""

import importlib
import sys

from . import bom, parts, scene


def args_after_dashdash():
    """Arguments passed to the script after Blender's ``--`` separator."""
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else []


def build(test=False, only=None):
    """Reset the file and run the part scripts in build order.

    test: build the pipeline test parts instead of the bike.
    only: list of part-module names to build (default: all, in order).
    Returns the registered part objects.
    """
    scene.reset()
    parts.reset()
    order = importlib.import_module("parts").BUILD_ORDER
    modules = ["_smoke"] if test else (only or order)
    unknown = [m for m in modules if m not in order and m != "_smoke"]
    if unknown:
        raise ValueError(f"Unknown part modules {unknown}; known: {order}")
    for name in modules:
        print(f"[kv650] building {name}")
        importlib.import_module(f"parts.{name}").build()
    built = parts.all_parts()
    problems = check(built, allow_test=test)
    if problems:
        raise RuntimeError("Model checks failed:\n  " + "\n  ".join(problems))
    return built


def check(objects, allow_test=False):
    """Return a list of problems that would break the web app or the BOM."""
    problems = []
    for obj in objects:
        code = obj.get("bom_code", "")
        if obj.name != code:
            problems.append(f"{obj.name}: object name differs from its BOM code {code!r}")
        if not bom.CODE_RE.match(obj.name):
            problems.append(f"{obj.name}: not a valid BOM code")
        elif bom.system_of(obj.name) == "TEST" and not allow_test:
            problems.append(f"{obj.name}: test part in a real build")
        if parts.is_assembly(obj):
            if not parts.children_of(obj):
                problems.append(f"{obj.name}: assembly has no components")
            continue
        if obj.get("level") == 2 and obj.parent is None:
            problems.append(f"{obj.name}: component is not parented to its assembly")
        if len(obj.data.polygons) == 0:
            problems.append(f"{obj.name}: mesh has no faces")
        if not obj.data.materials or any(m is None for m in obj.data.materials):
            problems.append(f"{obj.name}: missing material")
        if any(abs(s - 1.0) > 1e-6 for s in obj.scale):
            problems.append(f"{obj.name}: object scale is not 1; bake it into the mesh")
    return problems
