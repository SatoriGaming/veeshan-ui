from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from veeshan.config import Repo

EQUI = """<?xml version="1.0"?>
<XML ID="EQInterfaceDefinitionLanguage">
  <Schema xmlns="EverQuestData" xmlns:dt="EverQuestDataTypes"/>
  <Composite>
{includes}
  </Composite>
</XML>
"""


def window_xml(window: str, controls: list[str], decorations: list[str] = (), page: list[str] = ()) -> str:
    """A Window whose Controls are Buttons; ``page`` Controls live inside a nested Page."""
    els = [f'<Button item="{c}_item"><ScreenID>{c}</ScreenID></Button>' for c in controls]
    els += [f'<Label item="{d}"><Text>deco</Text></Label>' for d in decorations]
    pieces = [f"<Pieces>Button:{c}_item</Pieces>" for c in controls]
    pieces += [f"<Pieces>{d}</Pieces>" for d in decorations]
    if page:
        els += [f'<Button item="{c}_item"><ScreenID>{c}</ScreenID></Button>' for c in page]
        els.append(
            '<Page item="P_item"><ScreenID>P</ScreenID>'
            + "".join(f"<Pieces>{c}_item</Pieces>" for c in page)
            + "</Page>"
        )
        els.append('<TabBox item="Tabs_item"><ScreenID>Tabs</ScreenID><Pages>P_item</Pages></TabBox>')
        pieces.append("<Pieces>TabBox:Tabs_item</Pieces>")
    body = "\n".join(els)
    return (
        '<?xml version="1.0"?>\n<XML ID="EQInterfaceDefinitionLanguage">\n'
        f"{body}\n<Screen item=\"{window}\">{''.join(pieces)}</Screen>\n</XML>\n"
    )


def write_skin(root: Path, windows: dict[str, str], extra: dict[str, bytes] | None = None) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    incs = "\n".join(f"    <Include>{name}</Include>" for name in windows)
    (root / "EQUI.xml").write_text(EQUI.format(includes=incs))
    for name, xml in windows.items():
        (root / name).write_text(xml)
    for name, data in (extra or {}).items():
        (root / name).write_bytes(data)
    return root


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    root = tmp_path / "repo"
    (root / "skin" / "files").mkdir(parents=True)
    (root / "pyproject.toml").write_text("[project]\nname='x'\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
    return Repo(root)
