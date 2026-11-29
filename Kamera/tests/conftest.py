"""Gemeinsame Einstellungen für alle Tests."""

import pytest

import dartvision.config


@pytest.fixture(autouse=True)
def ohne_lokale_einstellungen(tmp_path, monkeypatch):
    """Die Tests sollen nicht von config/lokal.yaml des jeweiligen PCs abhängen."""
    monkeypatch.setattr(dartvision.config, "LOCAL_CONFIG", tmp_path / "lokal.yaml")
