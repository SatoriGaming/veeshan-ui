from veeshan.bags import layout, place

SPEC = {"layout": {
    "left": 0.05, "top": 0.10, "margin": 20, "gap": 6, "pitch_x": 100, "pitch_y": 200,
    "inventory_bags": 12, "bank_bags": 24, "bank_columns": 8,
}}
INV, BANK = (509, 495), (287, 390)


def test_4k_puts_inventory_bags_in_one_row_and_bank_bags_in_rows_of_8():
    pos = layout(SPEC, (3840, 2160), INV, BANK)
    assert pos["InventoryWindow"] == (192, 216)
    assert pos["BagInv1"] == (192 + 509 + 6, 216) and pos["BagInv10"] == (707 + 900, 216)
    bank = pos["BigBankWnd"]
    assert bank == (192, 216 + 495 + 6) and pos["BankWnd"] == bank
    assert pos["BagBank1"] == (192 + 287 + 6, bank[1])
    assert pos["BagBank9"] == (485, bank[1] + 200) and pos["BagBank24"] == (485 + 700, bank[1] + 400)


def test_every_window_stays_on_screen():
    for screen in [(1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)]:
        for name, (x, y) in [*layout(SPEC, screen, INV, BANK).items(), *layout(SPEC, screen, INV, (2000, 694)).items()]:
            assert 0 <= x <= screen[0] - 100 and 0 <= y <= screen[1] - 200, (screen, name)


def test_place_rewrites_a_section_and_adds_a_missing_one():
    ini = "[BagInv1]\r\nXRef=center\r\nYRef=center\r\nXPos=-1%\r\nYPos=2%\r\nWidth=96\r\n[Other]\r\nA=1\r\n"
    out = place(ini, "BagInv1", 384, 216, (3840, 2160))
    assert "[BagInv1]\r\nXRef=left\r\nYRef=top\r\nXPos=10.000000%\r\nYPos=10.000000%\r\nWidth=96\r\n[Other]" in out
    out = place(out, "BagInv9", 0, 0, (3840, 2160))
    assert out.endswith("[BagInv9]\r\nXRef=left\r\nYRef=top\r\nXPos=0.000000%\r\nYPos=0.000000%\r\n")
    assert "\n\n" not in out.replace("\r\n", "\n")


def test_a_bank_too_wide_for_bags_beside_it_opens_them_over_itself():
    wide = (2000, 694)
    for screen in [(1280, 720), (1920, 1080)]:
        pos = layout(SPEC, screen, INV, wide)
        bank = pos["BigBankWnd"]
        assert bank[0] + wide[0] <= screen[0] - 20 or bank[0] == 0, screen
        assert pos["BagBank1"] == bank, screen
    for screen, left in [((2560, 1440), 128), ((3840, 2160), 192)]:  # room beside it
        pos = layout(SPEC, screen, INV, wide)
        assert pos["BagBank1"] == (left + 2000 + 6, pos["BigBankWnd"][1])
