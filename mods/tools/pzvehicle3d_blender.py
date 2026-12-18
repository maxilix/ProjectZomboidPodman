"""Build a textured .glb of a Project Zomboid vehicle from its mod scripts, plus two preview renders.

Run inside Blender (tested with Blender 5.3):
  blender -b --factory-startup --python pzvehicle3d_blender.py -- \\
      <mod dir> <scripts/vehicles dir> <vehicle> <out.glb> [--full]

Meshes, textures and placement come from pzvehicle3d.resolve(). Writes <out.glb>,
<out>_side_left.png and <out>_three_quarter.png. ASCII FBX files need the `assimp` command.
Only the base texture is shown (no rust, damage or mask layer); glass is a fixed tint.
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from io_scene_fbx import parse_fbx  # type: ignore[import-not-found]  # Blender's FBX reader (binary only)
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pzscript import floats
from pzvehicle3d import resolve

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(args) < 4:
    sys.exit(__doc__)
mod_dir, scripts_dir, vehicle_name, out_glb = Path(args[0]), Path(args[1]), args[2], Path(args[3])

vehicle, pieces = resolve(scripts_dir, vehicle_name, "--full" in args[4:])
body_model = next(c for c in vehicle.children if c.header == "model")
vehicle_scale = float(body_model.get("scale") or 1.0)
body_offset = Vector(floats(body_model.get("offset"), (0.0, 0.0, 0.0)))
skin = next((c.get("texture") for c in vehicle.children if c.kind == "skin"), None)
tmp_dir = tempfile.TemporaryDirectory(prefix="pzvehicle3d-")


def pz_to_blender(v: Any) -> Any:
    """PZ vehicle space (x = left, y = up, z = front) to Blender (X = right, Y = front, Z = up)."""
    return Vector((-v.x, v.z, v.y))


def find_file(rel: str, ext: str) -> Path | None:
    """Find media/<folder>/<rel><ext>, ignoring case: in the mod first, then in the mods next to
    it (shared libraries such as KI5's damnlib); common/ before the mod root."""
    want = (rel + ext).lower()
    mods = [mod_dir] + sorted(d for d in mod_dir.parent.iterdir() if d.is_dir() and d != mod_dir)
    for mod in mods:
        for base in (mod / "common" / "media", mod / "media"):
            for folder in ("textures", "models_X"):
                root = base / folder
                if not root.is_dir():
                    continue
                for p in root.rglob("*" + ext):
                    if str(p.relative_to(root)).lower() == want:
                        return p
    return None


def binary_fbx(path: Path) -> Path:
    """Blender's FBX importer refuses ASCII FBX: convert those with assimp (the library the game
    uses to load FBX) into a temporary folder."""
    with open(path, "rb") as f:
        if f.read(18) == b"Kaydara FBX Binary":
            return path
    out = Path(tmp_dir.name) / f"{abs(hash(path))}_{path.name}"
    subprocess.run(["assimp", "export", str(path), str(out), "-ffbx"], check=True, capture_output=True)
    return out


def unit_scale(path: Path) -> float:
    """UnitScaleFactor of a binary FBX. Blender scales the scene by UnitScaleFactor / 100; the game
    ignores it [J: docs/scripts.md], so it is divided back out."""
    root, _ = parse_fbx.parse(str(path))
    for elem in root.elems:
        if elem.id == b"GlobalSettings":
            for props in elem.elems:
                if props.id == b"Properties70":
                    for p in props.elems:
                        if p.props[0] == b"UnitScaleFactor":
                            return float(p.props[-1])
    return 1.0


# --- import every FBX once --------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sources: dict[str, list[Any]] = {}     # FBX -> objects it created
fbx_scale: dict[str, float] = {}       # FBX -> factor from Blender units back to FBX units
for fbx in sorted({p.fbx for p in pieces}):
    found = find_file(fbx, ".fbx")
    if found is None:
        sys.exit(f"FBX not found: {fbx}")
    path = binary_fbx(found)
    fbx_scale[fbx] = 100.0 / unit_scale(path)
    print(f"FBX {fbx}: {found} (unit factor {fbx_scale[fbx]})")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    sources[fbx] = list(set(bpy.data.objects) - before)
tmp_dir.cleanup()


def find_source(fbx: str, obj: str) -> Any:
    """Mesh object of an imported FBX, chosen like ProcessedAiScene.findMesh [J: docs/scripts.md]:
    by name, case ignored, when the script gives `file|name`; otherwise the skinned mesh."""
    meshes = [o for o in sources[fbx] if o.type == "MESH"]
    if obj:
        # Blender renames a duplicate name "Body" to "Body.001": compare without that suffix.
        return next((o for o in meshes if re.sub(r"\.\d{3}$", "", o.name).lower() == obj.lower()), None)
    # UNVERIFIED: Blender does not keep the FBX order, so "first mesh" becomes "first by name".
    skinned = [o for o in meshes if any(m.type == "ARMATURE" for m in o.modifiers)]
    return min(skinned or meshes, key=lambda o: o.name, default=None)


# --- materials: one per (texture, transparent) --------------------------------
materials: dict[tuple[str | None, bool], Any] = {}


def material(texture: str | None, transparent: bool) -> Any:
    key = (texture, transparent)
    if key in materials:
        return materials[key]
    mat = bpy.data.materials.new(name=(texture or "missing").split("/")[-1] + ("_glass" if transparent else ""))
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.6
    path = find_file(texture, ".png") if texture else None
    if path is None:
        print(f"WARN texture not found: {texture} -> grey")
        bsdf.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1.0)
    else:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path))
        uv = nodes.new("ShaderNodeUVMap")
        # UNVERIFIED: first UV set = colour texture; the 2nd would be for damage/rust (vehicle_multiuv).
        uv.uv_map = "UVChannel_1"
        links.new(uv.outputs["UV"], tex.inputs["Vector"])
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if transparent:
            # The texture alpha is ~0 on the glass (the game's shader draws it): use a fixed
            # opacity instead so the windows show as tinted glass.
            bsdf.inputs["Alpha"].default_value = 0.6
            mat.surface_render_method = "BLENDED"
    materials[key] = mat
    return mat


# --- build the pieces -----------------------------------------------------------
collection = bpy.data.collections.new(vehicle_name)
bpy.context.scene.collection.children.link(collection)
for p in pieces:
    src = find_source(p.fbx, p.obj)
    if src is None:
        print(f"WARN {p.label}: object {p.obj or '(default)'} not found in {p.fbx}")
        continue
    if any(abs(a) > 1e-6 for a in p.rotate):
        print(f"WARN {p.label}: rotate {p.rotate} ignored")
    # Position in PZ space (before the vehicle scale): body, parts and wheels all hang under
    # translate(body offset) * scale(vehicle scale) [J: UI3DScene$VehicleRenderData.initVehicle,
    # initPartModel, initWheelModel, 42.23].
    pz_pos = Vector(p.offset) + body_offset
    # src.matrix_world = importer axis conversion and unit scale -> back to FBX units,
    # then the model scale (e.g. 0.1) and the vehicle scale (e.g. 0.9).
    s = fbx_scale[p.fbx] * p.scale * vehicle_scale
    mirror = Matrix.Scale(-1.0, 4, (1.0, 0.0, 0.0)) if p.invert_x else Matrix.Identity(4)
    m = Matrix.Translation(pz_to_blender(pz_pos) * vehicle_scale) @ mirror @ Matrix.Scale(s, 4) @ src.matrix_world
    mesh = src.data.copy()
    mesh.transform(m)
    if m.determinant() < 0:
        mesh.flip_normals()             # a mirror turns faces inside out
    obj = bpy.data.objects.new(p.label, mesh)
    collection.objects.link(obj)
    if "UVChannel_1" in mesh.uv_layers:
        mesh.uv_layers.active = mesh.uv_layers["UVChannel_1"]
    glass = any(w in p.label for w in ("Window", "Windshield"))
    mesh.materials.clear()
    mesh.materials.append(material(p.texture or skin, glass))

# drop the imported originals (meshes, armatures, empties)
for objs in sources.values():
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)

# --- export ---------------------------------------------------------------------------
out_glb.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out_glb), export_format="GLB")
print(f"EXPORTED {out_glb}")

# --- preview renders (workbench, textures, orthographic) --------------------------
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "TEXTURE"
scene.display.shading.light = "STUDIO"
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.render.film_transparent = False
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
# frame the whole vehicle: bounding box of every piece
corners = [o.matrix_world @ Vector(c) for o in collection.objects for c in o.bound_box]
lo = Vector([min(c[i] for c in corners) for i in range(3)])
hi = Vector([max(c[i] for c in corners) for i in range(3)])
center = (lo + hi) / 2
cam.data.ortho_scale = 1.2 * max(hi - lo)
views = {
    "side_left": (center + Vector((-30.0, 0.0, 0.0)), (math.radians(90), 0.0, math.radians(-90))),
    "three_quarter": (center + Vector((-20.0, 20.0, 12.0)), None),
}
for name, (loc, rot) in views.items():
    cam.location = loc
    if rot is None:
        direction = center - Vector(loc)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    else:
        cam.rotation_euler = rot
    scene.render.filepath = str(out_glb.with_name(f"{out_glb.stem}_{name}.png"))
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {scene.render.filepath}")
