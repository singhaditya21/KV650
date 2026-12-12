"""Material library built on the Principled BSDF.

Every material sticks to Principled BSDF inputs the glTF exporter can write:
base colour, metallic and roughness, plus the clearcoat, transmission,
anisotropy, thin-film (iridescence) and emissive-strength extensions.
"""

import bpy

_INPUTS = {
    "color": "Base Color",
    "metallic": "Metallic",
    "roughness": "Roughness",
    "ior": "IOR",
    "alpha": "Alpha",
    "specular": "Specular IOR Level",
    "anisotropy": "Anisotropic",
    "aniso_rotation": "Anisotropic Rotation",
    "transmission": "Transmission Weight",
    "coat": "Coat Weight",
    "coat_roughness": "Coat Roughness",
    "coat_ior": "Coat IOR",
    "emission": "Emission Color",
    "emission_strength": "Emission Strength",
    "thin_film": "Thin Film Thickness",
    "thin_film_ior": "Thin Film IOR",
    "sheen": "Sheen Weight",
}


def srgb(hex_or_rgb):
    """Convert an sRGB colour ('#RRGGBB' or 0-1 tuple) to linear RGB for shader inputs."""
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        rgb = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    else:
        rgb = tuple(hex_or_rgb)

    def to_linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(to_linear(c) for c in rgb)


def _principled_node(mat):
    if mat.node_tree is None:  # Blender before 5.0 needs nodes switched on
        mat.use_nodes = True
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    raise RuntimeError(f"Material {mat.name} has no Principled BSDF node")


def principled(name, **values):
    """Return the named material, creating it with the given BSDF values if new."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    bsdf = _principled_node(mat)
    for key, value in values.items():
        if key not in _INPUTS:
            raise KeyError(f"Unknown material input {key!r}")
        socket = bsdf.inputs[_INPUTS[key]]
        if key in ("color", "emission") and len(value) == 3:
            value = (*value, 1.0)
        socket.default_value = value
    if "color" in values:
        mat.diffuse_color = (*values["color"][:3], 1.0)
    mat.roughness = values.get("roughness", 0.5)
    mat.metallic = values.get("metallic", 0.0)
    # Closed opaque parts never show their inside, so export them single-sided.
    # See-through materials stay double-sided so both faces render.
    mat.use_backface_culling = values.get("transmission", 0.0) == 0.0
    if values.get("thin_film", 0.0) > 0.0:
        # The glTF exporter only writes KHR_materials_iridescence when the
        # material has its "glTF Material Output" group with a non-zero factor.
        # Thin Film Thickness becomes the maximum thickness.
        _gltf_output(mat, **{"Iridescence Factor": 1.0,
                             "Iridescence Thickness Minimum": values["thin_film"] * 0.6})
    return mat


def add_base_color(mat, image, tiles=(1.0, 1.0)):
    """Plug a colour image into a material's base colour, repeated tiles=(u, v) times."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = _principled_node(mat)
    if bsdf.inputs["Base Color"].is_linked:
        return mat
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (tiles[0], tiles[1], 1.0)
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def add_normal_map(mat, image, strength=1.0, tiles=None):
    """Plug a normal-map image into a material's base layer (the clear coat stays smooth).

    tiles: repeats per UV unit (box-mapped parts use metres), exported as a
    glTF texture transform.
    """
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = _principled_node(mat)
    if bsdf.inputs["Normal"].is_linked:
        return mat
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    if tiles:
        coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (tiles, tiles, 1.0)
        links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = strength
    links.new(tex.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _gltf_output(mat, **inputs):
    """Add the glTF exporter's settings node group to a material."""
    from io_scene_gltf2.blender.com.material_helpers import (
        create_settings_group, get_gltf_node_name)

    name = get_gltf_node_name()
    group = bpy.data.node_groups.get(name) or create_settings_group(name)
    node = mat.node_tree.nodes.new("ShaderNodeGroup")
    node.node_tree = group
    node.location = (300, -300)
    for socket_name, value in inputs.items():
        node.inputs[socket_name].default_value = value
    return node


def paint(name, color_hex, flake=0.35, roughness=0.38):
    """Metallic paint under a clear lacquer coat."""
    return principled(
        f"paint_{name}", color=srgb(color_hex), metallic=flake, roughness=roughness,
        coat=1.0, coat_roughness=0.03, coat_ior=1.5,
    )


def led(name, color_hex, strength=30.0):
    return principled(
        f"led_{name}", color=srgb(color_hex), roughness=0.2,
        emission=srgb(color_hex), emission_strength=strength,
    )


# Base library. Colours are sRGB hex; values are starting points to tune
# against reference photos.
_LIBRARY = {
    # Polished rather than a perfect mirror: tamed roughness avoids bloom-blown glare hotspots on fork stanchions.
    "chrome": dict(color=srgb("#e3e6ea"), metallic=1.0, roughness=0.17),
    "polished_aluminium": dict(color=srgb("#e6e8ea"), metallic=1.0, roughness=0.12),
    "brushed_aluminium": dict(color=srgb("#d4d6d8"), metallic=1.0, roughness=0.28),
    "cast_aluminium": dict(color=srgb("#b9bbbd"), metallic=1.0, roughness=0.55),
    "black_anodised": dict(color=srgb("#1c1c1e"), metallic=1.0, roughness=0.35),
    # Fork caps are anodised grey aluminium (fiche: grey LH/RH caps); slide bushes are PTFE-lined.
    "fork_cap_grey": dict(color=srgb("#5d6268"), metallic=1.0, roughness=0.38),
    "slide_bush": dict(color=srgb("#6b5a4a"), metallic=0.6, roughness=0.45),
    "spring_steel": dict(color=srgb("#2c2e31"), metallic=1.0, roughness=0.42),
    "copper_washer": dict(color=srgb("#b87333"), metallic=1.0, roughness=0.35),
    "copper_winding": dict(color=srgb("#c86d3b"), metallic=1.0, roughness=0.26),
    "braided_hose": dict(color=srgb("#222428"), metallic=0.45, roughness=0.48),
    "brass": dict(color=srgb("#c79c42"), metallic=1.0, roughness=0.28),
    "bearing_steel": dict(color=srgb("#b8bbbf"), metallic=1.0, roughness=0.25),
    "black_oxide": dict(color=srgb("#25272a"), metallic=0.92, roughness=0.38),
    "gasket_paper": dict(color=srgb("#3b4b43"), roughness=0.78, specular=0.25),
    "filter_paper": dict(color=srgb("#d8c896"), roughness=0.86, specular=0.20),
    "coolant_tank": dict(color=srgb("#dce3e0"), roughness=0.42, ior=1.49, transmission=0.42),
    "fork_anodised": dict(color=srgb("#1c1c1e"), metallic=1.0, roughness=0.34),
    "stainless_steel": dict(color=srgb("#c8c9cb"), metallic=1.0, roughness=0.22),
    "zinc_steel": dict(color=srgb("#9ea2a6"), metallic=1.0, roughness=0.4),
    "satin_black_frame": dict(color=srgb("#121212"), roughness=0.45, coat=0.4, coat_roughness=0.25),
    "tyre_rubber": dict(color=srgb("#161616"), roughness=0.88, specular=0.3),
    "tyre_rubber_rear": dict(color=srgb("#161616"), roughness=0.88, specular=0.3),
    "rubber": dict(color=srgb("#1a1a1a"), roughness=0.75, specular=0.35),
    "plastic_black_textured": dict(color=srgb("#141414"), roughness=0.68),
    "plastic_black_gloss": dict(color=srgb("#0c0c0c"), roughness=0.12, coat=0.6, coat_roughness=0.05),
    "glass_clear": dict(color=srgb("#ffffff"), roughness=0.02, ior=1.58, transmission=1.0),
    "screen_tint": dict(color=srgb("#b8c2c8"), roughness=0.03, ior=1.58, transmission=1.0),
    "lens_clear": dict(color=srgb("#ffffff"), roughness=0.05, ior=1.49, transmission=1.0),
    "lens_red": dict(color=srgb("#c0141a"), roughness=0.08, ior=1.49, transmission=0.9),
    "wheel_black": dict(color=srgb("#0b0b0c"), metallic=0.0, roughness=0.4,
                        coat=0.9, coat_roughness=0.08),
    "caliper_black": dict(color=srgb("#161617"), metallic=0.15, roughness=0.5,
                          coat=0.25, coat_roughness=0.3),
    "disc_steel": dict(color=srgb("#c3c5c7"), metallic=1.0, roughness=0.26),
    "engine_black": dict(color=srgb("#101113"), metallic=0.12, roughness=0.55,
                         coat=0.05, coat_roughness=0.40),
    "muffler_steel": dict(color=srgb("#b9bbbd"), metallic=1.0, roughness=0.33),
    "muffler_cap": dict(color=srgb("#3a3b3d"), metallic=0.9, roughness=0.4),
    "chain_steel": dict(color=srgb("#5a5b5d"), metallic=1.0, roughness=0.45),
    "radiator_core": dict(color=srgb("#2a2b2d"), metallic=0.8, roughness=0.5),
    "forged_steel": dict(color=srgb("#8e9194"), metallic=1.0, roughness=0.32),
    "friction_plate": dict(color=srgb("#3b3029"), roughness=0.9),
    "seat_vinyl": dict(color=srgb("#1d1e20"), roughness=0.70, specular=0.35),
    # Display panel: black when off; the web app draws the live dashboard into its emission.
    "tft_display": dict(color=srgb("#030405"), roughness=0.05, coat=1.0, coat_roughness=0.02),
    "tft_screen": dict(color=srgb("#05070a"), roughness=0.08, emission=srgb("#2a5a8a"),
                       emission_strength=1.2, coat=1.0, coat_roughness=0.02),
    "mirror_glass": dict(color=srgb("#dfe3e6"), metallic=1.0, roughness=0.01),
    "switch_red": dict(color=srgb("#c8102e"), roughness=0.4),
    "lens_amber": dict(color=srgb("#ff9a1f"), roughness=0.08, ior=1.49, transmission=0.85),
    # Heat-tinted stainless headers: a bronze-tinted metal. Thin film was tried
    # (Cycles swatches 60-150 nm) but renders teal in Three.js, so the tint lives
    # in the base colour, which every renderer shows the same way.
    "heat_blued_steel": dict(color=srgb("#8d7356"), metallic=1.0, roughness=0.40),
}


def get(name):
    """Return a material from the base library by name."""
    if name not in _LIBRARY:
        raise KeyError(f"No library material {name!r}; known: {sorted(_LIBRARY)}")
    return principled(name, **_LIBRARY[name])


def names():
    return sorted(_LIBRARY)
