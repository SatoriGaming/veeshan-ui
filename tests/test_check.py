from veeshan.check import ERROR, WARNING, added_controls, check

from conftest import window_xml, write_skin


def test_identical_skin_is_clean(tmp_path):
    files = {"EQUI_W.xml": window_xml("W", ["A", "B"])}
    base = write_skin(tmp_path / "base", files)
    built = write_skin(tmp_path / "built", files)
    assert check(base, built) == []


def test_missing_required_control_is_error_others_warn(tmp_path):
    base = write_skin(tmp_path / "base", {"EQUI_W.xml": window_xml("W", ["A", "B", "C"])})
    built = write_skin(tmp_path / "built", {"EQUI_W.xml": window_xml("W", ["A"])})
    problems = check(base, built, required={"W": {"B"}}, dropped={"W": {"C"}})
    assert [(p.severity, p.name) for p in problems] == [(ERROR, "B")]
    problems = check(base, built, required={"W": {"B"}})
    assert {(p.severity, p.name) for p in problems} == {(ERROR, "B"), (WARNING, "C")}


def test_missing_window_file_and_include(tmp_path):
    base = write_skin(
        tmp_path / "base",
        {"EQUI_W.xml": window_xml("W", ["A"]), "EQUI_New.xml": window_xml("New", [])},
        extra={"tex.tga": b"x"},
    )
    built = write_skin(tmp_path / "built", {"EQUI_W.xml": window_xml("Renamed", ["A"])})
    kinds = {(p.kind, p.name) for p in check(base, built)}
    assert ("missing-include", "EQUI_New.xml") in kinds
    assert ("missing-file", "tex.tga") in kinds
    assert ("missing-window", "W") in kinds
    assert all(p.severity == ERROR for p in check(base, built))


def test_includes_the_baseline_does_not_ship_are_ignored(tmp_path):
    # Daybreak's EQUI.xml includes SIDL.xml, which lives in uifiles/default instead.
    files = {"EQUI_W.xml": window_xml("W", []), "SIDL.xml": ""}
    base = write_skin(tmp_path / "base", files)
    built = write_skin(tmp_path / "built", files)
    (base / "SIDL.xml").unlink()
    (built / "SIDL.xml").unlink()
    assert check(base, built) == []


def test_only_files_limits_control_comparison(tmp_path):
    base = write_skin(tmp_path / "base", {"EQUI_W.xml": window_xml("W", ["A", "B"])})
    built = write_skin(tmp_path / "built", {"EQUI_W.xml": window_xml("W", ["A"])})
    assert check(base, built, only_files=set()) == []


def test_added_controls_between_baselines(tmp_path):
    old = write_skin(tmp_path / "old", {"EQUI_W.xml": window_xml("W", ["A"])})
    new = write_skin(
        tmp_path / "new",
        {"EQUI_W.xml": window_xml("W", ["A", "Auction"]), "EQUI_N.xml": window_xml("N", ["Z"])},
    )
    # Brand-new Window files aren't included: nothing of ours can depend on them yet.
    assert added_controls(old, new) == {"W": {"Auction"}}
