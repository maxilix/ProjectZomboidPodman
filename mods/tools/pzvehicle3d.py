#!/usr/bin/env python3
"""List the meshes of a Project Zomboid vehicle with their texture and placement, read from its scripts.

Usage: ./pzvehicle3d.py <scripts/vehicles dir> <vehicle> [--full]

Placement rule: ../docs/scripts.md (UI3DScene$VehicleRenderData, 42.23). The textured 3D export
itself runs in Blender (pzvehicle3d_blender.py), which imports resolve() from here.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from pzscript import Block, floats, load_dir

Vec3 = tuple[float, ...]
ZERO: Vec3 = (0.0, 0.0, 0.0)


@dataclass
class Piece:
    label: str                         # node name in the exported scene (part / model)
    fbx: str                           # e.g. "vehicles/Vehicles_87fordB700_Body"
    obj: str                           # object name inside the FBX ("" = let the loader choose)
    texture: str | None                # e.g. "Vehicles/Vehicles_87fordB700_Interior"; None = vehicle skin
    offset: Vec3 = ZERO                # PZ vehicle space, relative to the body offset, before the vehicle scale
    rotate: Vec3 = ZERO                # degrees
    scale: float = 1.0                 # model "scale" (0.1 = FBX centimetres to PZ units)
    invert_x: bool = False
    is_wheel: bool = False             # placed from a "wheel" block


# Templates of add-on parts that a stock vehicle does not show (armour, gear, rack, spares, spoiler).
# UNVERIFIED: KI5 picks these in Lua at spawn; this keyword list is a heuristic, not the game's rule.
OPTIONAL_TEMPLATE_WORDS = ("Armor", "NomadGear", "Roofrack", "SpareTires", "Spoiler")


def resolve(directory: Path, vehicle_name: str, full: bool = False) -> tuple[Block, list[Piece]]:
    """Meshes of a vehicle defined in `directory`. Raises ValueError if the vehicle or its model is missing."""
    blocks = load_dir(directory)
    models = {b.name: b for b in blocks if b.kind == "model"}
    templates = {b.name: b for b in blocks if b.kind == "template"}
    vehicle = next((b for b in blocks if b.kind == "vehicle" and b.name == vehicle_name), None)
    if vehicle is None:
        raise ValueError(f"vehicle {vehicle_name} not found in {directory}")
    body = next((c for c in vehicle.children if c.header == "model"), None)
    if body is None or not body.get("file"):
        raise ValueError(f"vehicle {vehicle_name} has no model {{ file = ... }} block")

    def piece(label: str, model_name: str | None, offset: Vec3 = ZERO, rotate: Vec3 = ZERO) -> Piece | None:
        model = models.get(model_name or "")
        mesh = model.get("mesh") if model else None
        if model is None or not mesh:
            print(f"  skip {label}: model {model_name} not defined in this mod", file=sys.stderr)
            return None
        fbx, _, obj = mesh.partition("|")
        return Piece(label, fbx, obj, model.get("texture"), offset, rotate,
                     float(model.get("scale") or 1.0),
                     (model.get("invertX") or "").lower() == "true")

    pieces: list[Piece] = []
    # Body: the vehicle's own model block; its texture is the skin. Its offset is the parent
    # frame of every piece and is added by the builder, so the piece itself has no offset.
    p = piece("Body", body.get("file"))
    if p:
        p.texture = None
        pieces.append(p)

    # Parts: from the templates, then from the vehicle itself; a vehicle part with models
    # replaces the template part. The first model of a part is the stock look.
    parts: dict[str, Block] = {}
    for name in vehicle.get_all("template"):
        tpl = templates.get(name)
        if tpl is None:
            print(f"  skip template {name}: not in this mod (base game)", file=sys.stderr)
            continue
        if not full and any(w in name for w in OPTIONAL_TEMPLATE_WORDS):
            print(f"  skip template {name}: optional add-on (use --full)", file=sys.stderr)
            continue
        for c in tpl.children:
            if c.kind == "part":
                parts.setdefault(c.name, c)
    for c in vehicle.children:
        # a vehicle part without model (e.g. Muffler) only tweaks the template part
        if c.kind == "part" and (any(m.kind == "model" for m in c.children) or c.name not in parts):
            parts[c.name] = c

    for part_name, part in parts.items():
        part_models = [m for m in part.children if m.kind == "model"]
        if not part_models or part_name.startswith("Tire"):
            continue   # wheels are placed from the vehicle "wheel" blocks below
        # GloveBox-like parts carry several always-visible models (interior, engine, roof)
        chosen = part_models if part_name == "GloveBox" else part_models[:1]
        for m in chosen:
            p = piece(f"{part_name}/{m.name}", m.get("file"),
                      floats(m.get("offset"), ZERO), floats(m.get("rotate"), ZERO))
            if p:
                pieces.append(p)

    # Wheels: offset of the matching "wheel" block, then offset/rotate of the tire's first model.
    wheels = {c.name: c for c in vehicle.children if c.kind == "wheel"}
    for part_name, part in parts.items():
        if not part_name.startswith("Tire"):
            continue
        wheel = wheels.get(part_name[len("Tire"):])
        part_models = [m for m in part.children if m.kind == "model"]
        if wheel is None or not part_models:
            continue
        m = part_models[0]
        offset = tuple(a + b for a, b in zip(floats(wheel.get("offset"), ZERO), floats(m.get("offset"), ZERO)))
        p = piece(f"{part_name}/{m.name}", m.get("file"), offset, floats(m.get("rotate"), ZERO))
        if p:
            p.is_wheel = True
            pieces.append(p)
    return vehicle, pieces


def main() -> int:
    parser = argparse.ArgumentParser(description="List the meshes of a vehicle, with texture and placement.")
    parser.add_argument("scripts", type=Path, help="folder of the vehicle scripts (media/scripts/vehicles)")
    parser.add_argument("vehicle", help="vehicle id, e.g. 87fordB700school")
    parser.add_argument("--full", action="store_true", help="include optional add-on parts (armour, racks...)")
    args = parser.parse_args()
    try:
        vehicle, pieces = resolve(args.scripts, args.vehicle, args.full)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    skin = next((c.get("texture") for c in vehicle.children if c.kind == "skin"), None)
    print(f"vehicle {vehicle.name}  skin={skin}")
    for p in pieces:
        print(f"  {p.label:45} {p.fbx.split('/')[-1]:30} {p.obj:28} tex={p.texture or '(skin)':45} "
              f"off={p.offset} rot={p.rotate} s={p.scale} invX={p.invert_x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
