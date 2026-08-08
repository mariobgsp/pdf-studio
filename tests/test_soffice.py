from pathlib import Path

import app.soffice as soffice


def test_finds_candidate(tmp_path, monkeypatch):
    fake = tmp_path / "soffice"
    fake.write_text("#!/bin/sh")
    monkeypatch.setattr(soffice, "CANDIDATES", [str(fake)])
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() == fake
    soffice.find_soffice.cache_clear()


def test_returns_none_when_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(soffice, "CANDIDATES", [str(tmp_path / "nope")])
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() is None
    assert soffice.libreoffice_available() is False
    soffice.find_soffice.cache_clear()


def test_uses_path_for_bare_name(tmp_path, monkeypatch):
    fake = tmp_path / "soffice"
    fake.write_text("#!/bin/sh")
    monkeypatch.setattr(soffice, "CANDIDATES", ["soffice"])
    monkeypatch.setattr(soffice.shutil, "which", lambda name: str(fake))
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() == fake
    soffice.find_soffice.cache_clear()
