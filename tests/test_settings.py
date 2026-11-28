from chuangguan_fuxian.settings import Settings


def test_empty_environment_values_use_safe_defaults(monkeypatch) -> None:
    for name in ("AI_BASE_URL", "AI_API_KEY", "AI_MODEL", "AI_TIMEOUT_SECONDS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AI_TIMEOUT_SECONDS", "")

    settings = Settings(_env_file=None)

    assert settings.ai_base_url == ""
    assert settings.ai_api_key.get_secret_value() == ""
    assert settings.ai_model == ""
    assert settings.ai_timeout_seconds == 30
