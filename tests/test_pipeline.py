import shutil
import subprocess
import zipfile

import pytest

from veeshan import uilog
from veeshan.baseline import import_baseline
from veeshan.build import build
from veeshan.check import load_control_map
from veeshan.deploy import deploy, package

from conftest import window_xml, write_skin

INI = b"[Main]\r\nUISkin=default_modern\r\nAtlasSkin=\r\n"


def _release(tmp_path, name, windows, extra=None):
    return write_skin(tmp_path / name, windows, extra={"default4k.ini": INI, **(extra or {})})


def test_import_build_overlay_and_profile_rename(repo, tmp_path):
    src = _release(tmp_path, "r1", {"EQUI_W.xml": window_xml("W", ["A"])}, {"tex.tga": b"stock"})
    report = import_baseline(repo, src, "2026-12-01")
    assert report.previous is None
    assert repo.baseline_release() == "2026-12-01"
    tags = subprocess.run(["git", "tag"], cwd=repo.root, capture_output=True, text=True).stdout
    assert "baseline-2026-12-01" in tags

    (repo.owned_files / "tex.tga").write_bytes(b"veeshan")
    out = build(repo)
    assert (out / "tex.tga").read_bytes() == b"veeshan"
    assert (out / "default4k.ini").read_bytes() == b"[Main]\r\nUISkin=veeshan_ui\r\nAtlasSkin=\r\n"
    # The Baseline itself is untouched.
    assert (repo.baseline / "tex.tga").read_bytes() == b"stock"


def test_second_import_reports_owned_changes_and_new_controls(repo, tmp_path):
    import_baseline(repo, _release(tmp_path, "r1", {"EQUI_W.xml": window_xml("W", ["A"])}), "2026-12-01")
    (repo.owned_files / "EQUI_W.xml").write_text(window_xml("W", ["A"]))

    r2 = _release(tmp_path, "r2", {"EQUI_W.xml": window_xml("W", ["A", "Auction"])})
    report = import_baseline(repo, r2, "2026-12-15")
    assert report.previous == "2026-12-01"
    assert report.owned_changed == ["EQUI_W.xml"]
    assert report.new_controls == {"W": {"Auction"}}
    assert load_control_map(repo.required_controls) == {"W": {"Auction"}}
    assert (repo.upgrades / "2026-12-15.md").exists()


def test_import_of_files_dropped_straight_into_the_baseline_folder(repo, tmp_path):
    r1 = _release(tmp_path, "r1", {"EQUI_W.xml": window_xml("W", ["A"])}, {"old.tga": b"x"})
    import_baseline(repo, r1, "2026-12-01")

    shutil.rmtree(repo.baseline)
    _release(repo.baseline.parent, repo.baseline.name, {"EQUI_W.xml": window_xml("W", ["A", "Auction"])})
    (repo.baseline / ".DS_Store").write_bytes(b"junk")
    report = import_baseline(repo, None, "2026-12-15")

    assert report.changed_files == ["EQUI_W.xml"]
    assert report.removed_files == ["old.tga"]
    assert report.added_files == []
    assert report.new_controls == {"W": {"Auction"}}
    assert (repo.baseline / "EQUI_W.xml").exists()
    assert not (build(repo) / ".DS_Store").exists()


def test_import_rejects_bad_release_and_non_skin(repo, tmp_path):
    with pytest.raises(SystemExit):
        import_baseline(repo, tmp_path, "Dec 1")
    with pytest.raises(SystemExit):
        import_baseline(repo, tmp_path, "2026-12-01")


def test_deploy_replaces_only_our_folder_and_package_zips(repo, tmp_path):
    import_baseline(repo, _release(tmp_path, "r1", {"EQUI_W.xml": window_xml("W", [])}), "2026-12-01")
    build(repo)
    eql = tmp_path / "EQL"
    (eql / "uifiles" / "default_modern").mkdir(parents=True)
    (eql / "uifiles" / "veeshan_ui").mkdir()
    (eql / "uifiles" / "veeshan_ui" / "stale.xml").write_text("old")

    target = deploy(repo, eql)
    assert (target / "EQUI.xml").exists()
    assert not (target / "stale.xml").exists()
    assert (eql / "uifiles" / "default_modern").exists()

    with zipfile.ZipFile(package(repo, "v0.1.0")) as zf:
        assert "veeshan_ui/EQUI.xml" in zf.namelist()


def test_deploy_refuses_without_uifiles(repo, tmp_path):
    with pytest.raises(SystemExit):
        deploy(repo, tmp_path / "nowhere")


def test_uilog_collapses_pet_instances(tmp_path):
    log = tmp_path / "UIErrors.txt"
    log.write_text(
        "UIErrorLog created at Wed Dec 02 07:06:11 2026\n"
        "[x] Error: Could not find child PetPanels in window PetInfoWindow\n\n"
        "[x] Error: Could not find child PetPanels in window PetInfoWindow_1\n"
        "[x] ScreenPiece CollectionsWnd referenced but not found in XML.\n"
    )
    errors = uilog.parse(log)
    assert [(e.window, e.control) for e in errors] == [
        ("CollectionsWnd", None),
        ("PetInfoWindow", "PetPanels"),
    ]
