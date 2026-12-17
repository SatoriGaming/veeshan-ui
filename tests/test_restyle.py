from pathlib import Path

from PIL import Image

from veeshan.restyle import Rules, restyle_ini, restyle_xml
from veeshan.textures import generate
from veeshan.tokens import Tokens

TOKENS = Tokens({
    "text": {"body": "#f1e7d4", "heading": "#f8d68c"},
    "gauge": {"hp": "#de3e48", "pet_hp": "#c96a4a", "aa": "#7eaaf4"},
    "surface": {"base": "#0f0a06"},
    "frame": {"alpha": 235},
})

RULES_TOML = """
[[text]]
from = [240, 240, 240]
to = "text.body"
[[text]]
from = [255, 255, 0]
to = "text.heading"
tags = ["TabTextActiveColor"]
[[gauge.by_type]]
types = ["16-21"]
to = "gauge.pet_hp"
[[gauge.by_color]]
from = [150, 0, 0]
to = "gauge.hp"
[[gauge.by_color]]
from = [51, 150, 51]
to = "gauge.aa"
[ini]
Alpha = "frame.alpha"
"""


def rules(tmp_path: Path) -> Rules:
    p = tmp_path / "restyle.toml"
    p.write_text(RULES_TOML)
    return Rules.load(p, TOKENS)


def test_text_colors_change_and_formatting_is_kept(tmp_path):
    src = "<Label item=\"L\">\r\n\t<TextColor>\r\n\t\t<R>240</R>\r\n\t\t<G>240</G>\r\n\t\t<B>240</B>\r\n\t</TextColor>\r\n</Label>"
    out = restyle_xml(src, rules(tmp_path))
    assert out == src.replace("<R>240", "<R>241").replace("<G>240", "<G>231").replace("<B>240", "<B>212")


def test_tag_restricted_rule_leaves_other_tags_alone(tmp_path):
    label = "<TextColor><R>255</R><G>255</G><B>0</B></TextColor>"
    tab = "<TabTextActiveColor><R>255</R><G>255</G><B>0</B></TabTextActiveColor>"
    r = rules(tmp_path)
    assert restyle_xml(label, r) == label
    assert "<R>248</R><G>214</G><B>140</B>" in restyle_xml(tab, r)


def test_gauge_type_beats_color(tmp_path):
    fill = "<FillTint><R>51</R><G>150</G><B>51</B></FillTint>"
    aa = f"<Gauge item=\"A\"><EQType>5</EQType>{fill}</Gauge>"
    pet = f"<Gauge item=\"P\"><EQType>16</EQType>{fill}</Gauge>"
    r = rules(tmp_path)
    assert "<R>126</R><G>170</G><B>244</B>" in restyle_xml(aa, r)
    assert "<R>201</R><G>106</G><B>74</B>" in restyle_xml(pet, r)


def test_fill_tint_outside_gauges_is_untouched(tmp_path):
    other = "<Slider item=\"S\"><FillTint><R>150</R><G>0</G><B>0</B></FillTint></Slider>"
    assert restyle_xml(other, rules(tmp_path)) == other


def test_missing_tab_colors_are_added_only_where_absent(tmp_path):
    p = tmp_path / "r.toml"
    p.write_text('[[add]]\nelement = "Page"\nafter = "TabText"\nset = [{ tag = "TabTextActiveColor", to = "text.heading" }]\n')
    r = Rules.load(p, TOKENS)
    bare = '\t<Page item="P">\r\n\t\t<TabText>Abilities</TabText>\r\n\t\t<TabIcon>X</TabIcon>\r\n\t</Page>'
    out = restyle_xml(bare, r)
    assert out == bare.replace(
        "</TabText>\r\n",
        "</TabText>\r\n\t\t<TabTextActiveColor>\r\n\t\t\t<R>248</R>\r\n\t\t\t<G>214</G>\r\n"
        "\t\t\t<B>140</B>\r\n\t\t</TabTextActiveColor>\r\n",
    )
    has = '<Page item="P">\n<TabText>A</TabText>\n<TabTextActiveColor><R>1</R><G>2</G><B>3</B></TabTextActiveColor>\n</Page>'
    assert restyle_xml(has, r) == has
    no_tab = '<Page item="P">\n<Pieces>X</Pieces>\n</Page>'
    assert restyle_xml(no_tab, r) == no_tab


def test_ini_values(tmp_path):
    ini = "[PlayerWindow]\r\nAlpha=255\r\nFadeToAlpha=255\r\nBGTint.alpha=255\r\n"
    assert restyle_ini(ini, rules(tmp_path)) == ini.replace("\nAlpha=255", "\nAlpha=235")


def test_surface_texture_keeps_alpha_size_and_format(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    Image.new("RGBA", (8, 4), (18, 18, 18, 128)).save(base / "bg.tga", compression="tga_rle")
    spec = tmp_path / "textures.toml"
    spec.write_text('noise = 0\n[surface]\n"bg.tga" = "surface.base"\n')
    out = tmp_path / "out"
    out.mkdir()
    assert generate(spec, TOKENS, base, out) == ["bg.tga"]
    img = Image.open(out / "bg.tga")
    assert img.size == (8, 4)
    assert img.convert("RGBA").getpixel((3, 2)) == (15, 10, 6, 128)


def test_flat_textures_skip_the_grain(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    for name in ("grainy.tga", "flat.tga"):
        Image.new("RGBA", (16, 16), (18, 18, 18, 255)).save(base / name)
    spec = tmp_path / "textures.toml"
    spec.write_text(
        'noise = 2\n[surface]\n"grainy.tga" = "surface.base"\n'
        '[flat]\n"flat.tga" = "surface.base"\n'
    )
    out = tmp_path / "out"
    out.mkdir()
    assert generate(spec, TOKENS, base, out) == ["grainy.tga", "flat.tga"]
    assert len(Image.open(out / "grainy.tga").convert("RGB").getcolors()) > 1
    assert Image.open(out / "flat.tga").convert("RGB").getcolors() == [(256, (15, 10, 6))]


def test_checkbox_labels_get_text_and_checked_colors(tmp_path):
    p = tmp_path / "r.toml"
    p.write_text(
        '[[add]]\nelement = "Button"\nafter = "Text"\n'
        'requires = ["<Style_Checkbox>true</Style_Checkbox>"]\n'
        'set = [{ tag = "TextColor", to = "text.body" }, '
        '{ tag = "UseCustomPressedColor", value = "true" }, '
        '{ tag = "PressedColor", to = "text.body" }]\n'
    )
    r = Rules.load(p, TOKENS)
    box = '<Button item="B">\n\t<Style_Checkbox>true</Style_Checkbox>\n\t<Text>Show basic</Text>\n</Button>'
    out = restyle_xml(box, r)
    assert "\t<Text>Show basic</Text>\n\t<TextColor>\n\t\t<R>241</R>" in out
    assert out.index("<TextColor>") < out.index("<UseCustomPressedColor>true</UseCustomPressedColor>") < out.index("<PressedColor>")
    # Already colored (e.g. the AA window's red/green Auto-Grant box): left alone.
    colored = box.replace("<Text>Show basic</Text>", "<Text>X</Text>\n\t<TextColor><R>255</R><G>0</G><B>0</B></TextColor>")
    assert restyle_xml(colored, r) == colored
    # Plain buttons and unlabeled checkboxes: left alone.
    plain = '<Button item="B">\n\t<Text>Done</Text>\n</Button>'
    assert restyle_xml(plain, r) == plain
    unlabeled = '<Button item="B">\n\t<Style_Checkbox>true</Style_Checkbox>\n\t<Text />\n</Button>'
    assert restyle_xml(unlabeled, r) == unlabeled
