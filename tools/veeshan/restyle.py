"""Restyle Rules: build-time mappings from Baseline visual values to Design Tokens.

They apply to every skin file, owned or not, so Windows we never redesign still
take on the Veeshan look, and keep it on every new Baseline. Edits are textual
(regex over the exact XML), never a parse-and-reserialize, so the files the client
reads keep Daybreak's formatting byte for byte apart from the changed numbers.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .tokens import RGB, Tokens

# <TextColor> <Alpha>?</Alpha> <R>..</R> <G>..</G> <B>..</B>
_COLOR = re.compile(
    r"(?P<open><(?P<tag>\w+)>\s*(?:<Alpha>\d+</Alpha>\s*)?<R>)(?P<r>\d+)"
    r"(?P<g1></R>\s*<G>)(?P<g>\d+)(?P<b1></G>\s*<B>)(?P<b>\d+)(?P<close></B>)"
)
_GAUGE = re.compile(r"<Gauge\b[^>]*>.*?</Gauge>", re.S)
_EQTYPE = re.compile(r"<EQType>\s*(\d+)\s*</EQType>")


@dataclass(frozen=True)
class ColorRule:
    source: RGB
    target: RGB
    tags: frozenset[str]


@dataclass(frozen=True)
class AddRule:
    """Insert ``values`` into each ``element`` that has an ``after`` line, sets none of
    the inserted tags yet, and contains every ``requires`` snippet.

    ``values`` are ``(tag, color)`` or ``(tag, "literal")`` pairs, written in order
    right after the ``after`` line, matching its indentation and line endings.
    """

    element: str
    after: str
    values: tuple[tuple[str, RGB | str], ...]
    requires: tuple[str, ...] = ()


@dataclass
class Rules:
    text: list[ColorRule] = field(default_factory=list)
    add: list[AddRule] = field(default_factory=list)
    gauge_by_color: dict[RGB, RGB] = field(default_factory=dict)
    gauge_by_type: dict[int, RGB] = field(default_factory=dict)
    ini: dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path, tokens: Tokens) -> Rules:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        rules = cls()
        for r in data.get("text", []):
            rules.text.append(
                ColorRule(tuple(r["from"]), tokens.color(r["to"]), frozenset(r.get("tags", ["TextColor"])))
            )
        for r in data.get("add", []):
            values = tuple(
                (v["tag"], tokens.color(v["to"]) if "to" in v else str(v["value"]))
                for v in r["set"]
            )
            rules.add.append(AddRule(r["element"], r["after"], values, tuple(r.get("requires", []))))
        for r in data.get("gauge", {}).get("by_color", []):
            rules.gauge_by_color[tuple(r["from"])] = tokens.color(r["to"])
        for r in data.get("gauge", {}).get("by_type", []):
            target = tokens.color(r["to"])
            for t in _expand_types(r["types"]):
                rules.gauge_by_type[t] = target
        for key, token in data.get("ini", {}).items():
            rules.ini[key] = str(tokens.get(token))
        return rules


def _expand_types(spec: list) -> list[int]:
    out: list[int] = []
    for item in spec:
        if isinstance(item, str) and "-" in item:
            lo, hi = (int(x) for x in item.split("-"))
            out.extend(range(lo, hi + 1))
        else:
            out.append(int(item))
    return out


def _sub_color(m: re.Match, target: RGB) -> str:
    r, g, b = target
    return f"{m['open']}{r}{m['g1']}{g}{m['b1']}{b}{m['close']}"


def _add_missing(text: str, rule: AddRule) -> str:
    block_re = re.compile(rf"<{rule.element}\b[^>]*>.*?</{rule.element}>", re.S)
    anchor_re = re.compile(rf"(?m)^(?P<indent>[ \t]*)<{rule.after}>.*?</{rule.after}>[ \t]*(?P<nl>\r?\n)")

    def block(m: re.Match) -> str:
        body = m.group(0)
        if any(f"<{tag}>" in body for tag, _ in rule.values):
            return body
        if not all(req in body for req in rule.requires):
            return body
        a = anchor_re.search(body)
        if not a:
            return body
        i, nl = a["indent"], a["nl"]
        inner = i + ("\t" if "\t" in i or not i else "  ")
        added = ""
        for tag, value in rule.values:
            if isinstance(value, tuple):
                r, g, b = value
                added += (
                    f"{i}<{tag}>{nl}{inner}<R>{r}</R>{nl}{inner}<G>{g}</G>{nl}"
                    f"{inner}<B>{b}</B>{nl}{i}</{tag}>{nl}"
                )
            else:
                added += f"{i}<{tag}>{value}</{tag}>{nl}"
        return body[: a.end()] + added + body[a.end():]

    return block_re.sub(block, text)


def restyle_xml(text: str, rules: Rules) -> str:
    for rule in rules.add:
        text = _add_missing(text, rule)

    def gauge(block: re.Match) -> str:
        body = block.group(0)
        t = _EQTYPE.search(body)
        by_type = rules.gauge_by_type.get(int(t.group(1))) if t else None

        def fill(m: re.Match) -> str:
            if m["tag"] != "FillTint":
                return m.group(0)
            source = (int(m["r"]), int(m["g"]), int(m["b"]))
            target = by_type or rules.gauge_by_color.get(source)
            return _sub_color(m, target) if target else m.group(0)

        return _COLOR.sub(fill, body)

    text = _GAUGE.sub(gauge, text)

    def color(m: re.Match) -> str:
        source = (int(m["r"]), int(m["g"]), int(m["b"]))
        for rule in rules.text:
            if m["tag"] in rule.tags and rule.source == source:
                return _sub_color(m, rule.target)
        return m.group(0)

    return _COLOR.sub(color, text)


def restyle_ini(text: str, rules: Rules) -> str:
    for key, value in rules.ini.items():
        text = re.sub(rf"(?m)^({re.escape(key)}=)\d+(\r?)$", rf"\g<1>{value}\g<2>", text)
    return text


def restyle_dir(skin_dir: Path, rules: Rules) -> int:
    """Apply the rules in place to every XML and Resolution Profile in ``skin_dir``."""
    changed = 0
    for path in sorted(skin_dir.glob("*.xml")) + sorted(skin_dir.glob("*.ini")):
        if path.name.endswith("Indicator.ini"):
            continue  # target ring and ground effects: their Alpha is not a window's opacity
        raw = path.read_bytes()
        text = raw.decode("latin-1")  # byte-preserving round trip
        new = restyle_xml(text, rules) if path.suffix == ".xml" else restyle_ini(text, rules)
        if new != text:
            path.write_bytes(new.encode("latin-1"))
            changed += 1
    return changed
