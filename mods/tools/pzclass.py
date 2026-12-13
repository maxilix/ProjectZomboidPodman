#!/usr/bin/env python3
"""Inspect a Java class of the installed Project Zomboid game, without a JDK.

Usage:
    pzclass.py [--jar JAR] methods CLASS [--all]
    pzclass.py [--jar JAR] disasm CLASS [METHOD]
    pzclass.py [--jar JAR] exposed CLASS

CLASS is a dotted or slashed name: zombie.vehicles.BaseVehicle, zombie/gameStates/ChooseGameInfo$Mod.
The jar defaults to $PZ_GAME_DIR/projectzomboid.jar (Steam flatpak install if PZ_GAME_DIR is unset).

- methods: methods *defined* by the class (public ones unless --all). `strings` on a .class file
  also lists the methods it merely calls, which is misleading.
- disasm: bytecode listing, with constant-pool references resolved (calls, fields, strings).
- exposed: whether LuaManager$Exposer references the class, i.e. whether Lua may call its methods.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_GAME_DIR = (
    Path.home()
    / ".var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/ProjectZomboid/projectzomboid"
)
EXPOSER_CLASS = "zombie/Lua/LuaManager$Exposer"
ACC_PUBLIC = 0x0001
ACC_STATIC = 0x0008

# Constant-pool tags (JVM specification, chapter 4.4).
UTF8, INTEGER, FLOAT, LONG, DOUBLE = 1, 3, 4, 5, 6
CLASS, STRING, FIELDREF, METHODREF, INTERFACE_METHODREF = 7, 8, 9, 10, 11
NAME_AND_TYPE, METHOD_HANDLE, METHOD_TYPE, DYNAMIC, INVOKE_DYNAMIC = 12, 15, 16, 17, 18
MODULE, PACKAGE = 19, 20

# Opcode mnemonics, in opcode order from 0x00 to 0xc9 (JVM specification, chapter 6.5).
MNEMONICS = (
    "nop", "aconst_null", "iconst_m1", "iconst_0", "iconst_1", "iconst_2", "iconst_3", "iconst_4",
    "iconst_5", "lconst_0", "lconst_1", "fconst_0", "fconst_1", "fconst_2", "dconst_0", "dconst_1",
    "bipush", "sipush", "ldc", "ldc_w", "ldc2_w", "iload", "lload", "fload", "dload", "aload",
    "iload_0", "iload_1", "iload_2", "iload_3", "lload_0", "lload_1", "lload_2", "lload_3",
    "fload_0", "fload_1", "fload_2", "fload_3", "dload_0", "dload_1", "dload_2", "dload_3",
    "aload_0", "aload_1", "aload_2", "aload_3", "iaload", "laload", "faload", "daload", "aaload",
    "baload", "caload", "saload", "istore", "lstore", "fstore", "dstore", "astore", "istore_0",
    "istore_1", "istore_2", "istore_3", "lstore_0", "lstore_1", "lstore_2", "lstore_3", "fstore_0",
    "fstore_1", "fstore_2", "fstore_3", "dstore_0", "dstore_1", "dstore_2", "dstore_3", "astore_0",
    "astore_1", "astore_2", "astore_3", "iastore", "lastore", "fastore", "dastore", "aastore",
    "bastore", "castore", "sastore", "pop", "pop2", "dup", "dup_x1", "dup_x2", "dup2", "dup2_x1",
    "dup2_x2", "swap", "iadd", "ladd", "fadd", "dadd", "isub", "lsub", "fsub", "dsub", "imul",
    "lmul", "fmul", "dmul", "idiv", "ldiv", "fdiv", "ddiv", "irem", "lrem", "frem", "drem", "ineg",
    "lneg", "fneg", "dneg", "ishl", "lshl", "ishr", "lshr", "iushr", "lushr", "iand", "land",
    "ior", "lor", "ixor", "lxor", "iinc", "i2l", "i2f", "i2d", "l2i", "l2f", "l2d", "f2i", "f2l",
    "f2d", "d2i", "d2l", "d2f", "i2b", "i2c", "i2s", "lcmp", "fcmpl", "fcmpg", "dcmpl", "dcmpg",
    "ifeq", "ifne", "iflt", "ifge", "ifgt", "ifle", "if_icmpeq", "if_icmpne", "if_icmplt",
    "if_icmpge", "if_icmpgt", "if_icmple", "if_acmpeq", "if_acmpne", "goto", "jsr", "ret",
    "tableswitch", "lookupswitch", "ireturn", "lreturn", "freturn", "dreturn", "areturn", "return",
    "getstatic", "putstatic", "getfield", "putfield", "invokevirtual", "invokespecial",
    "invokestatic", "invokeinterface", "invokedynamic", "new", "newarray", "anewarray",
    "arraylength", "athrow", "checkcast", "instanceof", "monitorenter", "monitorexit", "wide",
    "multianewarray", "ifnull", "ifnonnull", "goto_w", "jsr_w",
)
OPCODE = {name: code for code, name in enumerate(MNEMONICS)}

# Operand layout of every opcode that has operands; the others have none.
# byte: signed 1-byte value, short: signed 2-byte value, local: local variable index,
# cp1/cp2: 1- or 2-byte constant-pool index, branch2/branch4: relative jump target,
# reserved2: two bytes always zero (not printed).
OPERANDS: dict[int, tuple[str, ...]] = {
    OPCODE["bipush"]: ("byte",),
    OPCODE["sipush"]: ("short",),
    OPCODE["ldc"]: ("cp1",),
    OPCODE["ldc_w"]: ("cp2",),
    OPCODE["ldc2_w"]: ("cp2",),
    **{
        OPCODE[name]: ("local",)
        for name in ("iload", "lload", "fload", "dload", "aload",
                     "istore", "lstore", "fstore", "dstore", "astore", "ret")
    },
    OPCODE["iinc"]: ("local", "byte"),
    **{code: ("branch2",) for code in range(OPCODE["ifeq"], OPCODE["jsr"] + 1)},
    OPCODE["ifnull"]: ("branch2",),
    OPCODE["ifnonnull"]: ("branch2",),
    OPCODE["goto_w"]: ("branch4",),
    OPCODE["jsr_w"]: ("branch4",),
    **{code: ("cp2",) for code in range(OPCODE["getstatic"], OPCODE["invokestatic"] + 1)},
    OPCODE["invokeinterface"]: ("cp2", "byte", "byte"),
    OPCODE["invokedynamic"]: ("cp2", "reserved2"),
    OPCODE["new"]: ("cp2",),
    OPCODE["newarray"]: ("byte",),
    OPCODE["anewarray"]: ("cp2",),
    OPCODE["checkcast"]: ("cp2",),
    OPCODE["instanceof"]: ("cp2",),
    OPCODE["multianewarray"]: ("cp2", "byte"),
}
OPERAND_SIZE = {
    "byte": 1, "short": 2, "local": 1, "cp1": 1, "cp2": 2, "branch2": 2, "branch4": 4, "reserved2": 2,
}


@dataclass(frozen=True)
class Method:
    name: str
    descriptor: str
    access: int
    code: bytes | None  # None for abstract and native methods


@dataclass(frozen=True)
class ClassFile:
    name: str
    pool: tuple[tuple[int, ...] | str | None, ...]  # index 0 and the slot after a long/double are None
    methods: tuple[Method, ...]

    def text(self, index: int) -> str:
        """Readable form of a constant-pool entry: class name, member, string, number."""
        entry = self.pool[index]
        if entry is None:
            return "?"
        if isinstance(entry, str):
            return entry
        tag = entry[0]
        if tag in (CLASS, STRING, METHOD_TYPE, MODULE, PACKAGE):
            return self.text(entry[1])
        if tag in (FIELDREF, METHODREF, INTERFACE_METHODREF):
            return f"{self.text(entry[1])}.{self.text(entry[2])}"
        if tag == NAME_AND_TYPE:
            return f"{self.text(entry[1])}:{self.text(entry[2])}"
        if tag in (DYNAMIC, INVOKE_DYNAMIC):
            return f"dynamic:{self.text(entry[2])}"
        if tag == METHOD_HANDLE:
            return f"handle:{self.text(entry[2])}"
        return str(entry[1])  # integer, float, long, double

    def operand(self, index: int) -> str:
        """Constant-pool operand of an instruction: string literals quoted, the rest as text()."""
        entry = self.pool[index]
        if isinstance(entry, tuple) and entry[0] == STRING:
            return repr(self.text(index))
        return self.text(index)

    def class_names(self) -> set[str]:
        """Internal names of every class this class file refers to."""
        return {self.text(e[1]) for e in self.pool if isinstance(e, tuple) and e[0] == CLASS}


class Reader:
    """Big-endian cursor over the bytes of a class file."""

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0

    def take(self, size: int) -> bytes:
        chunk = self.data[self.pos:self.pos + size]
        if len(chunk) != size:
            raise ValueError("truncated class file")
        self.pos += size
        return chunk

    def u1(self) -> int:
        return self.take(1)[0]

    def u2(self) -> int:
        return int(struct.unpack(">H", self.take(2))[0])

    def u4(self) -> int:
        return int(struct.unpack(">I", self.take(4))[0])


def parse_class(data: bytes) -> ClassFile:
    """Read the constant pool and the methods of a class file; fields and attributes are skipped."""
    reader = Reader(data)
    if reader.u4() != 0xCAFEBABE:
        raise ValueError("not a class file")
    reader.take(4)  # minor and major version
    count = reader.u2()
    pool: list[tuple[int, ...] | str | None] = [None]
    while len(pool) < count:
        tag = reader.u1()
        if tag == UTF8:
            pool.append(reader.take(reader.u2()).decode("utf-8", "replace"))
        elif tag in (INTEGER, FLOAT):
            pool.append((tag, reader.u4()))
        elif tag in (LONG, DOUBLE):
            pool.append((tag, int(struct.unpack(">q", reader.take(8))[0])))
            pool.append(None)  # a long or a double takes two slots
        elif tag in (CLASS, STRING, METHOD_TYPE, MODULE, PACKAGE):
            pool.append((tag, reader.u2()))
        elif tag in (FIELDREF, METHODREF, INTERFACE_METHODREF, NAME_AND_TYPE, DYNAMIC, INVOKE_DYNAMIC):
            pool.append((tag, reader.u2(), reader.u2()))
        elif tag == METHOD_HANDLE:
            pool.append((tag, reader.u1(), reader.u2()))
        else:
            raise ValueError(f"unknown constant-pool tag {tag}")
    reader.take(2)  # access flags
    this_class = reader.u2()
    reader.take(2)  # super class
    reader.take(2 * reader.u2())  # interfaces
    for _ in range(reader.u2()):  # fields
        reader.take(6)
        skip_attributes(reader)
    methods = []
    for _ in range(reader.u2()):
        access, name, descriptor = reader.u2(), reader.u2(), reader.u2()
        code = None
        for _ in range(reader.u2()):
            attribute, length = reader.u2(), reader.u4()
            body = reader.take(length)
            if pool[attribute] == "Code":
                code_length = int(struct.unpack(">I", body[4:8])[0])  # after max_stack and max_locals
                code = body[8:8 + code_length]
        methods.append(Method(str(pool[name]), str(pool[descriptor]), access, code))
    partial = ClassFile("", tuple(pool), ())
    return ClassFile(partial.text(this_class), tuple(pool), tuple(methods))


def skip_attributes(reader: Reader) -> None:
    for _ in range(reader.u2()):
        reader.take(2)
        reader.take(reader.u4())


def disassemble(cls: ClassFile, code: bytes) -> Iterator[str]:
    """One line per instruction: offset, mnemonic, resolved operands."""
    pc = 0
    while pc < len(code):
        opcode = code[pc]
        name = MNEMONICS[opcode] if opcode < len(MNEMONICS) else f"op_{opcode:02x}"
        if name in ("tableswitch", "lookupswitch"):
            size = switch_size(code, pc)
            yield f"{pc:5d} {name}"
            pc += size
            continue
        if name == "wide":
            widened = code[pc + 1]
            size = 6 if widened == OPCODE["iinc"] else 4
            yield f"{pc:5d} wide {MNEMONICS[widened]} {int.from_bytes(code[pc + 2:pc + 4], 'big')}"
            pc += size
            continue
        operands = []
        offset = pc + 1
        for kind in OPERANDS.get(opcode, ()):
            size = OPERAND_SIZE[kind]
            raw = code[offset:offset + size]
            unsigned = int.from_bytes(raw, "big")
            signed = int.from_bytes(raw, "big", signed=True)
            if kind in ("cp1", "cp2"):
                operands.append(cls.operand(unsigned))
            elif kind in ("branch2", "branch4"):
                operands.append(f"-> {pc + signed}")
            elif kind == "local":
                operands.append(str(unsigned))
            elif kind != "reserved2":
                operands.append(str(signed))
            offset += size
        yield f"{pc:5d} {' '.join([name, *operands])}"
        pc = offset


def switch_size(code: bytes, pc: int) -> int:
    """Byte length of a tableswitch or lookupswitch instruction, padding included."""
    padding = (4 - (pc + 1) % 4) % 4
    start = pc + 1 + padding
    if code[pc] == OPCODE["tableswitch"]:
        low, high = (int(value) for value in struct.unpack(">ii", code[start + 4:start + 12]))
        return 1 + padding + 12 + 4 * (high - low + 1)
    pairs = int(struct.unpack(">i", code[start + 4:start + 8])[0])
    return 1 + padding + 8 + 8 * pairs


def entry_name(class_name: str) -> str:
    """Jar entry of a class: zombie.vehicles.BaseVehicle -> zombie/vehicles/BaseVehicle.class."""
    return class_name.removesuffix(".class").replace(".", "/") + ".class"


def read_class(jar: Path, class_name: str) -> ClassFile:
    with zipfile.ZipFile(jar) as archive:
        try:
            return parse_class(archive.read(entry_name(class_name)))
        except KeyError:
            raise SystemExit(f"pzclass: no class {class_name} in {jar}") from None


def default_jar() -> Path:
    return Path(os.environ.get("PZ_GAME_DIR", DEFAULT_GAME_DIR)) / "projectzomboid.jar"


def describe(method: Method) -> str:
    flags = ("public " if method.access & ACC_PUBLIC else "") + ("static " if method.access & ACC_STATIC else "")
    return f"{flags}{method.name}{method.descriptor}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect a Java class of the installed Project Zomboid.")
    parser.add_argument("--jar", type=Path, default=None, help="game jar (default: from PZ_GAME_DIR)")
    commands = parser.add_subparsers(dest="command", required=True)
    methods = commands.add_parser("methods", help="methods defined by the class")
    methods.add_argument("cls", metavar="CLASS")
    methods.add_argument("--all", action="store_true", help="also list non-public methods")
    disasm = commands.add_parser("disasm", help="bytecode listing")
    disasm.add_argument("cls", metavar="CLASS")
    disasm.add_argument("method", nargs="?", default=None, help="only methods with this exact name")
    exposed = commands.add_parser("exposed", help="whether Lua may call the class")
    exposed.add_argument("cls", metavar="CLASS")
    args = parser.parse_args(argv)
    jar = args.jar or default_jar()

    if args.command == "exposed":
        target = entry_name(args.cls).removesuffix(".class")
        found = target in read_class(jar, EXPOSER_CLASS).class_names()
        print(f"{target}: {'exposed' if found else 'NOT exposed'} to Lua")
        return 0 if found else 1

    cls = read_class(jar, args.cls)
    for method in cls.methods:
        if args.command == "methods" and (args.all or method.access & ACC_PUBLIC):
            print(describe(method))
        elif args.command == "disasm" and args.method in (None, method.name):
            print(f"=== {describe(method)}")
            if method.code is not None:
                for line in disassemble(cls, method.code):
                    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
