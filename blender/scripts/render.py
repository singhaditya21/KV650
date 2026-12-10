"""Build the model and render check images.

Run from the repo root:
    blender -b --factory-startup --python-exit-code 1 -P blender/scripts/render.py -- [options]
or use `npm run model:render -- [options]`.

Options (after --):
    --test                   render the pipeline test parts
    --only a,b               build only these part modules
    --views a,b              standard views to render (default: all); see kv650/studio.py
    --focus "A,B;C"          close-ups framing groups of parts by BOM code
    --focus-dir x,y,z        direction from the parts to the camera (default front right, above)
    --compare                also render every camera match in references/views.json
                             over its reference photo
    --engine eevee|cycles    render engine (default eevee; cycles is slower and more accurate)
    --samples N              render samples (default 64)
    --out DIR                output folder (default build/renders)
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kv650 import BUILD_DIR, pipeline, studio  # noqa: E402


def main():
    parser = argparse.ArgumentParser(prog="render.py")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--only", default="")
    parser.add_argument("--views", default=",".join(studio.VIEWS))
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--focus", default="",
                        help="semicolon-separated groups of part codes to frame close up, "
                             "e.g. 'SYS-C_01_front_wheel,SYS-C_05_front_caliper_right;SYS-C_10_rear_disc', "
                             "or 'all' for every part")
    parser.add_argument("--focus-dir", default="-0.75,-0.55,0.35",
                        help="direction from the parts to the camera (Blender axes)")
    parser.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--out", default=os.path.join(BUILD_DIR, "renders"))
    args = parser.parse_args(pipeline.args_after_dashdash())

    only = [m for m in args.only.split(",") if m] or None
    built = pipeline.build(test=args.test, only=only)
    studio.setup(engine=args.engine, samples=args.samples)

    for name in [v for v in args.views.split(",") if v and v != "none"]:
        if name not in studio.VIEWS:
            raise ValueError(f"Unknown view {name!r}; known: {list(studio.VIEWS)}")
        print(f"[kv650] rendered {studio.render_view(name, args.out)}")

    direction = tuple(float(v) for v in args.focus_dir.split(","))
    for group in [g for g in args.focus.split(";") if g]:
        codes = [c for c in group.split(",") if c]
        if codes == ["all"]:
            codes = [o.name for o in built]
        out = os.path.join(args.out, f"focus_{codes[0]}.png")
        print(f"[kv650] rendered {studio.render_focus(codes, out, direction)}")

    if args.compare:
        views = studio.load_reference_views()
        if not views:
            print("[kv650] no camera matches in references/views.json")
        for view in views:
            studio.compare(view, args.out)
            print(f"[kv650] compared {view['name']}")


main()
