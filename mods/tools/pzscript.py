"""Minimal reader for Project Zomboid script files (vehicles, models, templates).

The format is a tree of blocks `header { ... }` holding `key = value,` statements.
Only what the 3D preview needs is read; recipes and items are parsed but ignored.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Block:
    header: str                                   # e.g. "vehicle 87fordB700school", "part TireFrontLeft"
    values: list[tuple[str, str]] = field(default_factory=list)  # key = value, in file order
    children: list[Block] = field(default_factory=list)

    @property
    def kind(self) -> str:
        return self.header.split()[0] if self.header else ""

    @property
    def name(self) -> str:
        parts = self.header.split()
        return parts[-1] if len(parts) > 1 else ""

    def get(self, key: str) -> str | None:
        for k, v in self.values:
            if k.lower() == key.lower():
                return v
        return None

    def get_all(self, key: str) -> list[str]:
        return [v for k, v in self.values if k.lower() == key.lower()]


def parse(text: str) -> Block:
    """Parse one script file into a root block."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)   # block comments
    text = re.sub(r"(?m)^\s*//.*$", "", text)           # whole-line // comments
    root = Block("")
    stack = [root]
    buf = ""
    for ch in text:
        if ch == "{":
            child = Block(" ".join(buf.split()))
            stack[-1].children.append(child)
            stack.append(child)
            buf = ""
        elif ch == "}":
            _statement(stack[-1], buf)
            if len(stack) > 1:
                stack.pop()
            buf = ""
        elif ch == ",":
            _statement(stack[-1], buf)
            buf = ""
        else:
            buf += ch
    return root


def _statement(block: Block, buf: str) -> None:
    if "=" in buf:
        key, value = buf.split("=", 1)
        block.values.append((key.strip(), value.strip()))


def load_dir(directory: Path) -> list[Block]:
    """Parse every .txt file of a folder and return the blocks found in their `module` blocks."""
    blocks: list[Block] = []
    for path in sorted(directory.glob("*.txt")):
        root = parse(path.read_text(encoding="utf-8", errors="replace"))
        for module in root.children:
            blocks.extend(module.children)
    return blocks


def floats(value: str | None, default: tuple[float, ...]) -> tuple[float, ...]:
    """Read "1.0 2.0 3.0" as a tuple of floats."""
    if not value:
        return default
    return tuple(float(x) for x in value.split())
