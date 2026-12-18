"""Tests for pzscript.py and pzvehicle3d.py: a fake vehicle script in tmp_path, no game or Blender needed."""
from __future__ import annotations

from pathlib import Path

import pytest
from pzscript import parse
from pzvehicle3d import resolve

SCRIPT = """
module Test {
    /* block comment { with braces } */
    model Car_Body { mesh = vehicles/Car_Body|Body, scale = 0.1, }
    model Car_Interior { mesh = vehicles/Car_Body|Interior, texture = Vehicles/Car_Interior, scale = 0.1, }
    model Car_Engine { mesh = vehicles/Car_Body|Engine, scale = 0.1, }
    model Car_Wheel { mesh = vehicles/Car_Wheel, texture = Vehicles/Car_Wheel, scale = 0.1, invertX = TRUE, }
    model Car_DoorA { mesh = vehicles/Car_Body|DoorA, scale = 0.1, }
    model Car_DoorB { mesh = vehicles/Car_Body|DoorB, scale = 0.1, }
    model Car_Spoiler { mesh = vehicles/Car_Body|Spoiler, scale = 0.1, }
    template Car_Doors {
        part DoorFrontLeft { model Default { file = Car_DoorA, offset = 0 0.5 1, } }
    }
    template Car_Spoiler {
        part Spoiler { model Default { file = Car_Spoiler, } }
    }
    template Car_Tires {
        part TireFrontLeft { model Default { file = Car_Wheel, offset = 0.1 0 0, } }
    }
    vehicle Car {
        model { file = Car_Body, scale = 0.9, offset = 0 0.3 0, }
        skin { texture = Vehicles/Car_Shell, }
        template = Car_Doors,
        template = Car_Spoiler,
        template = Car_Tires,
        template = BaseGameTemplate,
        wheel FrontLeft { offset = 0.8 -0.2 1.5, }
        // whole-line comment = ignored
        part DoorFrontLeft { model Default { file = Car_DoorB, } }
        part GloveBox {
            model Interior { file = Car_Interior, }
            model Engine { file = Car_Engine, }
        }
    }
}
"""


@pytest.fixture
def scripts(tmp_path: Path) -> Path:
    (tmp_path / "car.txt").write_text(SCRIPT, encoding="utf-8")
    return tmp_path


def test_parse_ignores_comments() -> None:
    root = parse(SCRIPT)
    vehicle = next(b for b in root.children[0].children if b.kind == "vehicle")
    assert vehicle.name == "Car"
    assert vehicle.get_all("template") == ["Car_Doors", "Car_Spoiler", "Car_Tires", "BaseGameTemplate"]
    assert all("comment" not in k for k, _ in vehicle.values)


def test_resolve_stock_vehicle(scripts: Path) -> None:
    _, pieces = resolve(scripts, "Car")
    assert [p.label for p in pieces] == [
        "Body", "DoorFrontLeft/Default", "GloveBox/Interior", "GloveBox/Engine", "TireFrontLeft/Default"]
    body, door, interior, _, wheel = pieces
    # the body offset is the parent frame, added by the builder: not repeated on the body piece
    assert (body.obj, body.texture, body.offset, body.scale) == ("Body", None, (0.0, 0.0, 0.0), 0.1)
    # a vehicle part with a model replaces the template part, offset included
    assert (door.obj, door.offset) == ("DoorB", (0.0, 0.0, 0.0))
    assert interior.texture == "Vehicles/Car_Interior"
    # wheel = wheel block offset + tire model offset, not relative to the body
    assert wheel.is_wheel and wheel.invert_x
    assert wheel.offset == pytest.approx((0.9, -0.2, 1.5))
    assert wheel.obj == ""


def test_resolve_full_adds_optional_parts(scripts: Path) -> None:
    _, pieces = resolve(scripts, "Car", full=True)
    assert "Spoiler/Default" in [p.label for p in pieces]


def test_resolve_unknown_vehicle(scripts: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        resolve(scripts, "Truck")
