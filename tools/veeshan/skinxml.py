"""Read an EQ skin's XML into Windows and the Controls the client looks up in them.

The client finds a Window's children by ``ScreenID`` (falling back to the
``item`` name when no ScreenID is set), walking ``<Pieces>`` and ``<Pages>``
references. Elements without a ScreenID are never looked up by name, so they
are decoration, not Controls.

Each XML file is read on its own: Variant files (``EQUI_BuffWindow3.xml``)
reuse the same item names as their base file because the client loads one
instead of the other.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from lxml import etree

CHILD_TAGS = ("Pieces", "Pages")

_PARSER = etree.XMLParser(remove_comments=True, recover=True, huge_tree=True)


@dataclass(frozen=True)
class Element:
    item: str
    tag: str
    screen_id: str | None
    children: tuple[str, ...]


@dataclass
class SkinFile:
    name: str
    elements: dict[str, Element] = field(default_factory=dict)

    def windows(self) -> list[str]:
        """Top-level Screens: Screens that no other element in this file uses as a child."""
        referenced = {c for el in self.elements.values() for c in el.children}
        return [
            el.item
            for el in self.elements.values()
            if el.tag == "Screen" and el.item not in referenced
        ]

    def controls(self, window: str) -> set[str]:
        """Names the client can look up inside ``window``."""
        found: set[str] = set()
        seen: set[str] = set()
        stack = list(self.elements[window].children)
        while stack:
            item = stack.pop()
            if item in seen:
                continue
            seen.add(item)
            el = self.elements.get(item)
            if el is None:
                continue
            if el.screen_id:
                found.add(el.screen_id)
            stack.extend(el.children)
        return found

    def missing_references(self) -> set[str]:
        return {
            c for el in self.elements.values() for c in el.children if c not in self.elements
        }


def _child_name(text: str) -> str:
    # <Pieces>Screen:PetInfoBacking</Pieces> or <Pieces>ADW_AbilityDescription</Pieces>
    return text.strip().split(":", 1)[-1].strip()


def _localname(tag: object) -> str | None:
    if not isinstance(tag, str):
        return None
    return etree.QName(tag).localname


def parse_file(path: Path) -> SkinFile:
    return _parse_cached(path.resolve(), path.stat().st_mtime_ns)


@cache
def _parse_cached(path: Path, _mtime: int) -> SkinFile:
    root = etree.parse(str(path), _PARSER).getroot()
    skin_file = SkinFile(path.name)
    if root is None:
        return skin_file
    for el in root:
        tag = _localname(el.tag)
        item = el.get("item")
        if tag is None or not item:
            continue
        screen_id = None
        children: list[str] = []
        for sub in el:
            sub_tag = _localname(sub.tag)
            if sub_tag == "ScreenID" and sub.text:
                screen_id = sub.text.strip()
            elif sub_tag in CHILD_TAGS and sub.text and sub.text.strip():
                children.append(_child_name(sub.text))
        skin_file.elements[item] = Element(item, tag, screen_id, tuple(children))
    return skin_file


def includes(skin_dir: Path) -> list[str]:
    """Files listed as ``<Include>`` in the skin's ``EQUI.xml``."""
    root = etree.parse(str(skin_dir / "EQUI.xml"), _PARSER).getroot()
    return [
        el.text.strip()
        for el in root.iter()
        if _localname(el.tag) == "Include" and el.text and el.text.strip()
    ]
