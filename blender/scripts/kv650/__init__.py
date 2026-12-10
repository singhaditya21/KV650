"""Shared helpers for scripting the KV650 model in Blender.

Coordinate conventions (Blender space, Z up):
  - 1 Blender unit = 1 metre, modelled at 1:1 scale.
  - The bike's nose points to -Y. Rider's left is +X, rider's right is -X.
  - Ground is Z = 0. The centreline is X = 0. Y = 0 is the midpoint of the wheelbase.

The glTF exporter converts to glTF's Y-up space, where the nose points to +Z.
"""

import os

SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_DIR = os.path.abspath(os.path.join(SCRIPTS_DIR, "..", ".."))
BUILD_DIR = os.path.join(REPO_DIR, "build")
REFERENCES_DIR = os.path.join(REPO_DIR, "references")
