"""Tests for pzclass.py: class files are built in memory, no JDK and no game needed."""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path

import pytest
import pzclass


def utf8(text: str) -> bytes:
    raw = text.encode()
    return struct.pack(">BH", pzclass.UTF8, len(raw)) + raw


def ref(tag: int, *indexes: int) -> bytes:
    return struct.pack(">B" + "H" * len(indexes), tag, *indexes)


def method(access: int, name: int, descriptor: int, code: bytes) -> bytes:
    """Method entry with a single Code attribute (constant 7 is the string "Code")."""
    body = struct.pack(">HHI", 2, 2, len(code)) + code + struct.pack(">HH", 0, 0)
    return struct.pack(">HHHH", access, name, descriptor, 1) + struct.pack(">HI", 7, len(body)) + body


def build_class(extra_class: str = "zombie/Foo") -> bytes:
    """A class "Demo" with a public greet() returning "hello", a private hidden() with a branch,
    a long constant (two pool slots) and a reference to the class `extra_class`."""
    pool = [
        utf8("Demo"),                      # 1
        ref(pzclass.CLASS, 1),             # 2  this class
        utf8("java/lang/Object"),          # 3
        ref(pzclass.CLASS, 3),             # 4  super class
        utf8("greet"),                     # 5
        utf8("()Ljava/lang/String;"),      # 6
        utf8("Code"),                      # 7
        utf8("hello"),                     # 8
        ref(pzclass.STRING, 8),            # 9
        utf8("hidden"),                    # 10
        utf8("()V"),                       # 11
        struct.pack(">Bq", pzclass.LONG, 42),  # 12 and 13
        utf8("after"),                     # 14
        utf8(extra_class),                 # 15
        ref(pzclass.CLASS, 15),            # 16
        utf8(""),                          # 17
        ref(pzclass.STRING, 17),           # 18
    ]
    count = 1 + len(pool) + 1  # slot 0, the entries, the second slot of the long
    greet = bytes([pzclass.OPCODE["ldc"], 9, pzclass.OPCODE["areturn"]])
    # 0 iconst_0, 1 ifeq +4 (to 5), 4 nop, 5 ldc "" , 7 pop, 8 return
    hidden = bytes([pzclass.OPCODE["iconst_0"], pzclass.OPCODE["ifeq"], 0, 4, pzclass.OPCODE["nop"],
                    pzclass.OPCODE["ldc"], 18, pzclass.OPCODE["pop"], pzclass.OPCODE["return"]])
    return b"".join([
        struct.pack(">IHHH", 0xCAFEBABE, 0, 65, count),
        *pool,
        struct.pack(">HHHHH", 0x0021, 2, 4, 0, 0),  # access, this, super, no interfaces, no fields
        struct.pack(">H", 2),
        method(pzclass.ACC_PUBLIC, 5, 6, greet),
        method(0x0002, 10, 11, hidden),  # private
        struct.pack(">H", 0),  # no class attributes
    ])


def make_jar(tmp_path: Path, entries: dict[str, bytes]) -> Path:
    jar = tmp_path / "game.jar"
    with zipfile.ZipFile(jar, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return jar


def test_parse_reads_name_methods_and_pool() -> None:
    cls = pzclass.parse_class(build_class())
    assert cls.name == "Demo"
    assert [(m.name, m.descriptor, m.access) for m in cls.methods] == [
        ("greet", "()Ljava/lang/String;", pzclass.ACC_PUBLIC),
        ("hidden", "()V", 0x0002),
    ]
    assert cls.text(12) == "42"
    assert cls.pool[13] is None  # second slot of the long
    assert cls.text(14) == "after"  # entries after a long keep their index


def test_rejects_non_class_data() -> None:
    with pytest.raises(ValueError, match="not a class file"):
        pzclass.parse_class(b"PK\x03\x04 not a class")
    with pytest.raises(ValueError, match="truncated"):
        pzclass.parse_class(build_class()[:40])


def test_disassemble_resolves_strings_and_branches() -> None:
    cls = pzclass.parse_class(build_class())
    greet, hidden = cls.methods
    assert greet.code is not None and hidden.code is not None
    assert list(pzclass.disassemble(cls, greet.code)) == ["    0 ldc 'hello'", "    2 areturn"]
    lines = list(pzclass.disassemble(cls, hidden.code))
    assert lines[1] == "    1 ifeq -> 5"
    assert lines[3] == "    5 ldc ''"  # an empty string stays empty, not '?'
    assert lines[-1] == "    8 return"


def test_entry_name_accepts_dotted_slashed_and_nested_names() -> None:
    assert pzclass.entry_name("zombie.vehicles.BaseVehicle") == "zombie/vehicles/BaseVehicle.class"
    assert pzclass.entry_name("zombie/gameStates/ChooseGameInfo$Mod") == "zombie/gameStates/ChooseGameInfo$Mod.class"
    assert pzclass.entry_name("Demo.class") == "Demo.class"


def test_methods_lists_public_only_unless_all(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    jar = make_jar(tmp_path, {"Demo.class": build_class()})
    assert pzclass.main(["--jar", str(jar), "methods", "Demo"]) == 0
    assert capsys.readouterr().out == "public greet()Ljava/lang/String;\n"
    pzclass.main(["--jar", str(jar), "methods", "Demo", "--all"])
    assert capsys.readouterr().out.splitlines() == ["public greet()Ljava/lang/String;", "hidden()V"]


def test_disasm_filters_by_method_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    jar = make_jar(tmp_path, {"Demo.class": build_class()})
    pzclass.main(["--jar", str(jar), "disasm", "Demo", "greet"])
    assert capsys.readouterr().out.splitlines() == [
        "=== public greet()Ljava/lang/String;", "    0 ldc 'hello'", "    2 areturn",
    ]


def test_exposed_checks_the_lua_exposer(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exposer = build_class(extra_class="zombie/vehicles/BaseVehicle")
    jar = make_jar(tmp_path, {pzclass.EXPOSER_CLASS + ".class": exposer})
    assert pzclass.main(["--jar", str(jar), "exposed", "zombie.vehicles.BaseVehicle"]) == 0
    assert capsys.readouterr().out == "zombie/vehicles/BaseVehicle: exposed to Lua\n"
    assert pzclass.main(["--jar", str(jar), "exposed", "zombie.core.physics.CarController"]) == 1


def test_missing_class_is_a_clear_error(tmp_path: Path) -> None:
    jar = make_jar(tmp_path, {"Demo.class": build_class()})
    with pytest.raises(SystemExit, match="no class zombie.Missing"):
        pzclass.main(["--jar", str(jar), "methods", "zombie.Missing"])


def test_default_jar_follows_pz_game_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PZ_GAME_DIR", str(tmp_path))
    assert pzclass.default_jar() == tmp_path / "projectzomboid.jar"
