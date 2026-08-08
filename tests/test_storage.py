import os
import time

from app.storage import Storage


def test_save_and_get_upload(tmp_path):
    s = Storage(tmp_path)
    rec = s.save_upload("doc.pdf", b"%PDF-1.4 fake")
    assert rec.name == "doc.pdf"
    assert rec.size == len(b"%PDF-1.4 fake")
    got = s.get_upload(rec.id)
    assert got is not None
    assert got.name == "doc.pdf"
    assert got.path.read_bytes() == b"%PDF-1.4 fake"


def test_get_missing_upload(tmp_path):
    s = Storage(tmp_path)
    assert s.get_upload("nope") is None


def test_register_and_get_output(tmp_path):
    s = Storage(tmp_path)
    out = s.outputs_dir / "merged.pdf"
    out.write_bytes(b"%PDF-1.4 result")
    rec = s.register_output(out, "merged.pdf")
    assert rec.name == "merged.pdf"
    assert rec.path.exists()
    got = s.get_output(rec.id)
    assert got is not None
    assert got.path.read_bytes() == b"%PDF-1.4 result"


def test_register_output_sanitizes_display_name(tmp_path):
    s = Storage(tmp_path)
    out = s.outputs_dir / "merged.pdf"
    out.write_bytes(b"%PDF-1.4 result")
    rec = s.register_output(out, "../../evil.pdf")
    assert rec.name == "evil.pdf"
    assert rec.path.parent == s.outputs_dir
    assert rec.path.exists()


def test_sweep_deletes_old_files(tmp_path):
    s = Storage(tmp_path)
    old = s.save_upload("old.pdf", b"old")
    fresh = s.save_upload("fresh.pdf", b"fresh")
    os.utime(old.path, (time.time() - 7200, time.time() - 7200))
    deleted = s.sweep(max_age_seconds=3600)
    assert deleted == 1
    assert s.get_upload(old.id) is None
    assert s.get_upload(fresh.id) is not None


def test_sweep_keeps_fresh_files(tmp_path):
    s = Storage(tmp_path)
    rec = s.save_upload("a.pdf", b"a")
    assert s.sweep(max_age_seconds=3600) == 0
    assert s.get_upload(rec.id) is not None
