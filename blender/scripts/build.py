"""Build the KV650 model and export it.

Run from the repo root:
    blender -b --factory-startup --python-exit-code 1 -P blender/scripts/build.py -- [options]
or use `npm run model:build` / `npm run model:test`.

Options (after --):
    --test             build the pipeline test parts instead of the bike
    --only a,b         build only these part modules
    --out PATH         .glb path (default build/kv650_raw.glb)
    --save-blend       also save build/kv650.blend for inspection in Blender
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from kv650 import BUILD_DIR, export, pipeline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(prog="build.py")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--only", default="")
    parser.add_argument("--out", default=os.path.join(BUILD_DIR, "kv650_raw.glb"))
    parser.add_argument("--save-blend", action="store_true")
    args = parser.parse_args(pipeline.args_after_dashdash())

    only = [m for m in args.only.split(",") if m] or None
    built = pipeline.build(test=args.test, only=only)
    if not built:
        raise RuntimeError("No parts were built. Add part modules to "
                           "blender/scripts/parts/__init__.py BUILD_ORDER, or use --test.")

    glb = export.export_glb(args.out, built)
    manifest = export.write_manifest(os.path.splitext(args.out)[0] + "_parts.json", built)
    print(f"[kv650] exported {len(built)} parts to {glb}")
    print(f"[kv650] manifest written to {manifest}")

    if args.save_blend:
        blend = os.path.join(BUILD_DIR, "kv650.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print(f"[kv650] saved {blend}")


main()
