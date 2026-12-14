"""Tests for pzvehicles.py: game and mods are small folders written in tmp_path, no game needed."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
import pzvehicles
from pzvehicles import Block, KeyValue

TEMPLATES = """
module Base
{
    /* a comment { with braces } */
    template vehicle GasTank
    {
        part GasTank
        {
            itemType = Base.SmallGasTank;Base.BigGasTank,
            container
            {
                contentType = Gasoline,
            }
        }
    }
    template vehicle Seats
    {
        part SeatFrontLeft { container { capacity = 20, } }
        part SeatFrontRight { container { capacity = 20, } }
        passenger FrontLeft { }
        wheel FrontLeft { front = true, }
    }
    template vehicle Sedan
    {
        mass = 800,
        maxSpeed = 70f,
        template = GasTank,
        template = Seats/part/SeatFront*,
        part Engine { }
    }
    item SmallGasTank2 { MaxCapacity = 40, }
    item BigGasTank2 { MaxCapacity = 60, }
}
"""

VEHICLES = """
module Base
{
    vehicle Car
    {
        mechanicType = 2,
        template! = Sedan,
        template = Seats/wheel/Front*,
        maxSpeed = 90,
        engineQuality = 65
        part Seat*
        {
            container { capacity = 25, }
        }
        part TruckBed
        {
            container { capacity = 100, }
        }
        part TireFrontLeft
        {
            container { contentType = Air, capacity = 35, }
        }
        part DoorFrontLeft { }
    }
    vehicle CarBurnt
    {
        mass = 1000,
    }
}
"""


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def game(tmp_path: Path) -> Path:
    root = tmp_path / "game"
    write(root / "media/scripts/vehicles/templates.txt", TEMPLATES)
    write(root / "media/scripts/vehicles/car.txt", VEHICLES)
    names = {"IGUI_VehicleNameCar": "Family Car", "IGUI_Other": "ignored"}
    write(root / "media/lua/shared/Translate/EN/IG_UI.json", json.dumps(names))
    return root


def mod(folder: Path, version: str, body: str) -> None:
    write(folder / version / "mod.info", "id=x\n")
    write(folder / version / "media/scripts/vehicles/mod.txt", f"module Base {{ {body} }}")


# ---- parsing ----

def test_parse_lines_blocks_and_comments() -> None:
    root = pzvehicles.parse_script("/* x = 1, */ module Base\n{\n vehicle A\n {\n a = 1, b = 2 3\n c=x\n }\n}")
    module = root.items[0]
    assert isinstance(module, Block) and module.header == "module Base"
    vehicle = module.items[0]
    assert isinstance(vehicle, Block) and vehicle.header == "vehicle A"
    assert vehicle.items == [KeyValue("a", "1"), KeyValue("b", "2 3"), KeyValue("c", "x")]


@pytest.mark.parametrize(("text", "expected"), [("70f", 70), ("0.8", 0.8), ("3.0", 3), ("van", "van")])
def test_number(text: str, expected: object) -> None:
    assert pzvehicles.number(text) == expected


# ---- resolution ----

def test_vehicle_row(game: Path) -> None:
    database = pzvehicles.build(game, (42, 23, 0), [])
    row = database.row("Base.Car")
    assert row["display_name"] == "Family Car"
    assert (row["mass"], row["maxSpeed"], row["engineQuality"]) == ("800", "90", "65")  # template! then override
    assert row["has_engine"] == "true"
    assert row["fuel_capacity"] == "40-60"  # items SmallGasTank2/BigGasTank2: mechanicType 2 appended
    assert row["seat_storage"] == "50"  # `part Seat*` changed both copied seats to 25
    assert row["other_storage"] == "100"  # the tire's air is not storage
    assert (row["wheels"], row["doors"]) == ("1", "1")
    assert row["engineForce"] == ""  # not set: the game default applies
    assert row["script"] == "vehicles/car.txt"


def test_template_part_selector_copies_only_matching_parts(game: Path) -> None:
    database = pzvehicles.build(game, (42, 23, 0), [])
    resolved = pzvehicles.Resolved()
    database.apply(resolved, database.templates["Sedan"])
    assert sorted(resolved.parts) == ["Engine", "GasTank", "SeatFrontLeft", "SeatFrontRight"]
    assert resolved.passengers == {}  # Seats/part/... copies parts only


def test_burnt_vehicle_flags(game: Path) -> None:
    row = pzvehicles.build(game, (42, 23, 0), []).row("Base.CarBurnt")
    assert (row["burnt_or_smashed"], row["has_engine"], row["fuel_capacity"]) == ("true", "false", "")


# ---- mods ----

def test_mod_version_folder_and_redefinition(game: Path, tmp_path: Path) -> None:
    mods = tmp_path / "mods"
    mod(mods / "Tuned", "42.0", "vehicle Car { mass = 1 }")
    mod(mods / "Tuned", "42.13", "vehicle Car { mass = 2 }")
    mod(mods / "Tuned", "42.30", "vehicle Car { mass = 3 }")  # newer than the game: not read
    write(mods / "Tuned/common/media/scripts/vehicles/new.txt", "module Base { vehicle Kart { mass = 5 } }")
    write(mods / "docs/readme.txt", "module Base { vehicle Fake { } }")  # no mod.info: not a mod
    database = pzvehicles.build(game, (42, 23, 0), [mods])
    assert database.row("Base.Car")["mass"] == "2"
    assert database.row("Base.Car")["source"] == "Tuned"
    assert database.row("Base.Car")["also_defined_in"] == "Base"
    assert database.row("Base.Kart")["mass"] == "5"
    assert "Base.Fake" not in database.vehicles


def test_mod_names_txt_and_fallback(game: Path, tmp_path: Path) -> None:
    mods = tmp_path / "mods"
    mod(mods / "Old", "42.0", "vehicle Truck { mass = 1 }")
    mod(mods / "Old", "42.20", "vehicle Truck { mass = 2 }")
    write(mods / "Old/42.0/media/lua/shared/Translate/EN/IG_UI_EN.txt",
          'IGUI_EN = {\n    IGUI_VehicleNameTruck = "Old Truck",\n}\n')
    database = pzvehicles.build(game, (42, 23, 0), [mods])
    assert database.row("Base.Truck")["mass"] == "2"
    assert database.row("Base.Truck")["display_name"] == "Old Truck"  # only in 42.0: fallback


# ---- game version ----

def test_version_from_disassembly() -> None:
    lines = ["    0 new zombie/core/GameVersion", "    3 dup", "    4 bipush 42", "    6 bipush 23",
             "    8 iconst_0", "    9 ldc_w '-RC4'", "   12 invokespecial zombie/core/GameVersion.<init>"]
    assert pzvehicles.version_from_disassembly(lines) == (42, 23, 0)
    assert pzvehicles.version_from_disassembly(["    0 return"]) is None


@pytest.mark.parametrize(("text", "expected"), [("42.13", (42, 13, 0)), ("42.13.1", (42, 13, 1)),
                                                ("42", None), ("common", None)])
def test_parse_version(text: str, expected: object) -> None:
    assert pzvehicles.parse_version(text) == expected


# ---- command line ----

def test_main_writes_sorted_csv(game: Path, tmp_path: Path) -> None:
    output = tmp_path / "out.csv"
    assert pzvehicles.main(["--game", str(game), "--game-version", "42.23", "-o", str(output)]) == 0
    rows = list(csv.DictReader(output.open(encoding="utf-8")))
    assert [row["id"] for row in rows] == ["Base.Car", "Base.CarBurnt"]
    assert list(rows[0]) == list(pzvehicles.COLUMNS)
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith(".out.csv")] == []  # no temp file left


def test_main_rejects_bad_version(game: Path) -> None:
    with pytest.raises(SystemExit):
        pzvehicles.main(["--game", str(game), "--game-version", "abc"])
