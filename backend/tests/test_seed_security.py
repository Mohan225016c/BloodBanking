import pytest

from backend.seed import seed


def test_seed_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("ALLOW_DEV_SEED", raising=False)
    with pytest.raises(RuntimeError, match="ALLOW_DEV_SEED=1"):
        seed()


def test_seed_is_disabled_in_production_even_with_opt_in(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("ALLOW_DEV_SEED", "1")
    monkeypatch.setenv("DEV_SEED_PASSWORD", "long-private-seed-password")
    with pytest.raises(RuntimeError, match="disabled in production"):
        seed()
