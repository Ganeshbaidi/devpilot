from main import get_allowed_origins


def test_uses_the_local_site_by_default(monkeypatch):
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    assert get_allowed_origins() == ["http://localhost:5173"]


def test_reads_the_live_sites_from_the_setting(monkeypatch):
    monkeypatch.setenv(
        "ALLOWED_ORIGINS", "https://a.example.com/, https://b.example.com"
    )
    assert get_allowed_origins() == ["https://a.example.com", "https://b.example.com"]
