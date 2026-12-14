#!/usr/bin/env python3
"""Export the stats of every vehicle (base game and mods) to a CSV table.

Usage:
    pzvehicles.py [--game DIR] [--game-version X.Y] [--mods DIR]... [-o OUT.csv]

--game is the game's `projectzomboid` folder ($PZ_GAME_DIR, else the Steam flatpak install).
--mods is a folder of mods, such as mods/KI5; repeat it for several folders. For each mod, the
scripts are read from `common/` plus the highest version folder not above the game version, which
is read from the jar unless --game-version is given.

Vehicle scripts are resolved like VehicleScript.Load (42.23 bytecode): `template! = X` loads the
whole body of the vehicle template X in place; `template = X` copies its parts, passengers and
wheels; `template = X/part/Y` copies only the parts named Y.
"""

from __future__ import annotations

import argparse
import copy
import csv
import fnmatch
import json
import os
import re
import sys
import tempfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pzclass

Version = tuple[int, int, int]

# Vehicle-level keys copied as is into the table, in column order.
STATS = (
    "mechanicType", "mass", "engineForce", "engineQuality", "engineLoudness", "maxSpeed",
    "brakingForce", "stoppingMovementForce", "rollInfluence", "steeringIncrement", "steeringClamp",
    "suspensionStiffness", "suspensionCompression", "suspensionDamping", "maxSuspensionTravelCm",
    "suspensionRestLength", "wheelFriction", "offRoadEfficiency", "frontEndHealth", "rearEndHealth",
    "playerDamageProtection", "engineRepairLevel", "seats", "isSmallVehicle", "engineRPMType",
)
COLUMNS = (
    "source", "id", "display_name", "burnt_or_smashed", "has_engine", *STATS,
    "wheels", "doors", "fuel_capacity", "seat_storage", "other_storage", "also_defined_in", "script",
)
VERSION_DIR = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")
NAME_KEY = "IGUI_VehicleName"


# ---- script parsing ----

@dataclass
class KeyValue:
    key: str
    value: str


@dataclass
class Block:
    header: str  # "vehicle Van", "part GasTank", "container"...: words joined by one space
    items: list[KeyValue | Block] = field(default_factory=list)


def parse_script(text: str) -> Block:
    """Parse a script file into a tree of blocks and `key = value` lines."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    stack = [Block("")]
    pending = ""

    def flush() -> bool:
        nonlocal pending
        if "=" not in pending:
            return False
        key, value = pending.split("=", 1)
        stack[-1].items.append(KeyValue(key.strip(), value.strip()))
        pending = ""
        return True

    for char in text:
        if char == "{":
            block = Block(" ".join(pending.split()))
            pending = ""
            stack[-1].items.append(block)
            stack.append(block)
        elif char == "}":
            flush()
            pending = ""
            if len(stack) > 1:
                stack.pop()
        elif char == ",":
            if not flush():
                pending = ""
        elif char == "\n":
            flush()
        else:
            pending += char
    return stack[0]


def number(value: str) -> int | float | str:
    """"70f" -> 70, "0.8" -> 0.8; anything else is returned unchanged."""
    try:
        result = float(value.strip().rstrip("fF"))
    except ValueError:
        return value
    return int(result) if result.is_integer() else result


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8-sig", errors="replace")


# ---- resolution ----

@dataclass
class Part:
    values: dict[str, str] = field(default_factory=dict)
    container: dict[str, str] = field(default_factory=dict)


@dataclass
class Resolved:
    values: dict[str, str] = field(default_factory=dict)
    parts: dict[str, Part] = field(default_factory=dict)
    passengers: dict[str, Part] = field(default_factory=dict)
    wheels: dict[str, Part] = field(default_factory=dict)

    def group(self, kind: str) -> dict[str, Part] | None:
        return {"part": self.parts, "passenger": self.passengers, "wheel": self.wheels}.get(kind)


@dataclass
class Vehicle:
    source: str
    module: str
    name: str
    script: str
    body: Block


@dataclass
class Database:
    templates: dict[str, Block] = field(default_factory=dict)
    vehicles: dict[str, Vehicle] = field(default_factory=dict)
    redefined: dict[str, list[str]] = field(default_factory=dict)
    capacities: dict[str, int | float] = field(default_factory=dict)  # item name -> MaxCapacity
    names: dict[str, str] = field(default_factory=dict)  # vehicle name -> English display name
    resolved_templates: dict[str, Resolved] = field(default_factory=dict)

    def add_script(self, root: Block, source: str, script: str) -> None:
        for module in root.items:
            if not isinstance(module, Block) or not module.header.startswith("module"):
                continue
            module_name = (module.header.split() + ["Base"])[1]
            for block in module.items:
                if isinstance(block, Block):
                    self.add_block(block, source, module_name, script)

    def add_block(self, block: Block, source: str, module: str, script: str) -> None:
        words = block.header.split()
        if words[:2] == ["template", "vehicle"] and len(words) > 2:
            # UNVERIFIED: two templates with the same name: we assume the last one loaded wins.
            self.templates[words[2]] = block
        elif words[:1] == ["vehicle"] and len(words) > 1:
            full_id = f"{module}.{words[1]}"
            if full_id in self.vehicles:
                self.redefined.setdefault(full_id, []).append(self.vehicles[full_id].source)
            # UNVERIFIED: a vehicle defined twice: we assume the last definition replaces the first.
            self.vehicles[full_id] = Vehicle(source, module, words[1], script, block)
        elif words[:1] == ["item"] and len(words) > 1:
            for item in block.items:
                if isinstance(item, KeyValue) and item.key.lower() == "maxcapacity":
                    capacity = number(item.value)
                    if not isinstance(capacity, str):
                        self.capacities[words[1]] = capacity

    def add_scripts(self, folder: Path, source: str) -> None:
        for path in sorted(folder.rglob("*.txt")):
            self.add_script(parse_script(read_text(path)), source, path.relative_to(folder).as_posix())

    def add_names(self, folder: Path, overwrite: bool = True) -> None:
        """Read the IGUI_VehicleName* keys of an English Translate folder (B42 .json, B41 .txt)."""
        found: dict[str, str] = {}
        for path in sorted(folder.glob("IG_UI*.json")):
            text = read_text(path)
            try:
                data = json.loads(text)
            except ValueError:
                data = dict(re.findall(r'"(\w+)"\s*:\s*"((?:[^"\\]|\\.)*)"', text))
            if isinstance(data, dict):
                found.update({k: str(v) for k, v in data.items() if k.startswith(NAME_KEY)})
        for path in sorted(folder.glob("IG_UI_EN.txt")):
            pattern = rf'^\s*({NAME_KEY}\w+)\s*=\s*"(.*)"\s*,?\s*$'
            found.update(re.findall(pattern, read_text(path), flags=re.MULTILINE))
        for key, value in found.items():
            name = key[len(NAME_KEY):]
            if overwrite or name not in self.names:
                self.names[name] = value

    def template(self, name: str, depth: int) -> Resolved | None:
        name = name.split(".")[-1].strip()
        if name not in self.resolved_templates:
            if name not in self.templates:
                return None
            resolved = Resolved()
            self.apply(resolved, self.templates[name], depth + 1)
            self.resolved_templates[name] = resolved
        return self.resolved_templates[name]

    def apply(self, target: Resolved, body: Block, depth: int = 0) -> None:
        """Load a vehicle (or template) body into `target`, in file order, like VehicleScript.Load."""
        if depth > 50:
            return
        for item in body.items:
            if isinstance(item, Block):
                apply_block(target, item)
            elif item.key == "template!":
                whole = self.templates.get(item.value.split(".")[-1].strip())
                if whole is not None:
                    self.apply(target, whole, depth + 1)
            elif item.key == "template":
                self.copy_template(target, item.value, depth)
            else:
                target.values[item.key] = item.value

    def copy_template(self, target: Resolved, value: str, depth: int) -> None:
        name, _, rest = value.partition("/")
        source = self.template(name, depth)
        if source is None:
            return
        kind, _, selector = rest.partition("/")
        kinds = [kind.strip()] if rest else ["part", "passenger", "wheel"]
        for each in kinds:
            copied = source.group(each)
            destination = target.group(each)
            if copied is None or destination is None:
                continue
            for part_name, part in copied.items():
                if not rest or fnmatch.fnmatchcase(part_name, selector.strip()):
                    destination[part_name] = copy.deepcopy(part)

    def capacity(self, part: Part, mechanic_type: str) -> tuple[float, float] | None:
        """Container capacity of a part: its own `capacity`, else MaxCapacity of its possible items."""
        own = number(part.container.get("capacity", "0"))
        if not isinstance(own, str) and own > 0:
            return own, own
        found = []
        for item_type in part.values.get("itemType", "").split(";"):
            item = item_type.split(".")[-1].strip()
            # UNVERIFIED: the game appends mechanicType to itemType (SmallGasTank -> SmallGasTank1);
            # inferred from the base item names, not read in the code.
            value = self.capacities.get(item, self.capacities.get(item + mechanic_type))
            if item and value is not None:
                found.append(value)
        return (min(found), max(found)) if found else None

    def row(self, full_id: str) -> dict[str, str]:
        vehicle = self.vehicles[full_id]
        resolved = Resolved()
        self.apply(resolved, vehicle.body)
        values = resolved.values
        fuel: list[float] = []
        seat_storage = other_storage = 0.0
        for part_name, part in resolved.parts.items():
            content = part.container.get("contentType", "")
            if part_name == "GasTank" or content == "Gasoline":
                capacity = self.capacity(part, values.get("mechanicType", "1").strip())
                if capacity is not None:
                    fuel = [capacity[0], capacity[1]] if not fuel else [fuel[0] + capacity[0], fuel[1] + capacity[1]]
                continue
            if not part.container or content:
                continue  # no container, or a fluid (tire air...)
            capacity = self.capacity(part, values.get("mechanicType", "1").strip())
            if capacity is None:
                continue
            if part_name.startswith("Seat"):
                seat_storage += capacity[1]
            else:
                other_storage += capacity[1]
        cells = {
            "source": vehicle.source,
            "id": full_id,
            "display_name": self.names.get(vehicle.name, ""),
            "burnt_or_smashed": flag(re.search(r"burnt|smashed", vehicle.name, re.IGNORECASE) is not None),
            "has_engine": flag("Engine" in resolved.parts),
            **{key: show(number(values[key])) if key in values else "" for key in STATS},
            "wheels": str(len(resolved.wheels)),
            "doors": str(sum(1 for name in resolved.parts if name.startswith("Door"))),
            "fuel_capacity": "" if not fuel else show_range(fuel[0], fuel[1]),
            "seat_storage": show(seat_storage),
            "other_storage": show(other_storage),
            "also_defined_in": ";".join(self.redefined.get(full_id, [])),
            "script": vehicle.script,
        }
        return cells


def apply_block(target: Resolved, block: Block) -> None:
    """`part X {...}` changes part X, or every existing part matching a pattern such as Seat*."""
    words = block.header.split()
    if len(words) < 2:
        return
    group = target.group(words[0])
    if group is None:
        return
    pattern = words[1]
    # UNVERIFIED: a `*` pattern only changes parts that already exist (copied from a template).
    names = [name for name in group if fnmatch.fnmatchcase(name, pattern)] if "*" in pattern else [pattern]
    for name in names:
        part = group.setdefault(name, Part())
        for item in block.items:
            if isinstance(item, KeyValue):
                part.values[item.key] = item.value
            elif item.header == "container":
                part.container.update({kv.key: kv.value for kv in item.items if isinstance(kv, KeyValue)})


def flag(value: bool) -> str:
    return "true" if value else "false"


def show(value: float | str) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def show_range(low: float, high: float) -> str:
    return show(low) if low == high else f"{show(low)}-{show(high)}"


# ---- folders and versions ----

def parse_version(text: str) -> Version | None:
    match = VERSION_DIR.fullmatch(text)
    if match is None:
        return None
    return int(match[1]), int(match[2]), int(match[3] or 0)


def mod_roots(mod: Path, game: Version) -> list[Path]:
    """`common/` plus the highest version folder not above the game version (B41 layout: the mod)."""
    versions = []
    for child in mod.iterdir():
        version = parse_version(child.name)
        if child.is_dir() and version is not None and version <= game:
            versions.append((version, child))
    best = max(versions)[1] if versions else mod
    return [mod / "common", best]


def is_mod(folder: Path) -> bool:
    candidates = [folder, folder / "common", *folder.glob("[0-9]*")]
    return any((candidate / "mod.info").is_file() for candidate in candidates)


def version_from_disassembly(lines: Iterable[str]) -> Version | None:
    """The first `new GameVersion(major, minor, patch, ...)` of Core.<clinit>."""
    numbers: list[int] | None = None
    for line in lines:
        words = line.split()
        if len(words) < 2:
            continue
        if words[1] == "new" and words[-1] == "zombie/core/GameVersion":
            numbers = []
        elif numbers is not None and words[1].startswith("iconst_") and words[1][7:].isdigit():
            numbers.append(int(words[1][7:]))
        elif numbers is not None and words[1] in ("bipush", "sipush"):
            numbers.append(int(words[2]))
        elif numbers is not None and words[1] == "invokespecial":
            return (numbers[0], numbers[1], numbers[2]) if len(numbers) >= 3 else None
    return None


def game_version(game: Path) -> Version:
    core = pzclass.read_class(game / "projectzomboid.jar", "zombie.core.Core")
    for method in core.methods:
        if method.name == "<clinit>" and method.code is not None:
            version = version_from_disassembly(pzclass.disassemble(core, method.code))
            if version is not None:
                return version
    raise ValueError("game version not found in zombie.core.Core; use --game-version")


def build(game: Path, version: Version, mod_folders: Sequence[Path]) -> Database:
    database = Database()
    database.add_scripts(game / "media" / "scripts", "Base")
    database.add_names(game / "media" / "lua" / "shared" / "Translate" / "EN")
    mods = [mod for folder in mod_folders for mod in sorted(folder.iterdir()) if mod.is_dir() and is_mod(mod)]
    for mod in mods:
        for root in mod_roots(mod, version):
            if (root / "media" / "scripts").is_dir():
                database.add_scripts(root / "media" / "scripts", mod.name)
            database.add_names(root / "media" / "lua" / "shared" / "Translate" / "EN")
    # Display names only: fall back to the other folders of a mod (some mods keep their names in an
    # older version folder the game does not read; the game may then show no name).
    for mod in mods:
        for folder in sorted(mod.glob("**/Translate/EN")):
            database.add_names(folder, overwrite=False)
    return database


def write_csv(rows: list[dict[str, str]], output: Path) -> None:
    """Atomic write: temporary file in the same folder, then rename."""
    handle, temporary = tempfile.mkstemp(dir=output.parent, prefix=f".{output.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, output)
    except BaseException:
        os.unlink(temporary)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the stats of every vehicle to CSV.")
    parser.add_argument("--game", type=Path, default=Path(os.environ.get("PZ_GAME_DIR", pzclass.DEFAULT_GAME_DIR)),
                        help="game folder (default: $PZ_GAME_DIR, else the Steam flatpak install)")
    parser.add_argument("--game-version", default=None, help="X.Y or X.Y.Z (default: read from the jar)")
    parser.add_argument("--mods", type=Path, action="append", default=[], help="folder of mods (repeatable)")
    parser.add_argument("-o", "--output", type=Path, default=Path("vehicles.csv"), help="CSV file to write")
    args = parser.parse_args(argv)
    if args.game_version is None:
        version = game_version(args.game)
    else:
        parsed = parse_version(args.game_version)
        if parsed is None:
            parser.error(f"--game-version: expected X.Y or X.Y.Z, got {args.game_version!r}")
        version = parsed
    database = build(args.game, version, args.mods)
    rows = [database.row(full_id) for full_id in database.vehicles]
    rows.sort(key=lambda row: (row["source"] != "Base", row["source"].lower(), row["id"].lower()))
    write_csv(rows, args.output)
    print(f"{len(rows)} vehicles (game {'.'.join(map(str, version))}) -> {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
