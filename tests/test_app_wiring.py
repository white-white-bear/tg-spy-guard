# -*- coding: utf-8 -*-
from spyguard.app import ALLOWED_UPDATES, build_application
from spyguard.config import Config


def test_config_from_env_and_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "BOT_TOKEN=123:abc\nGUARD_CHAT_ID=-100123\nADMIN_CHAT_ID=42\n"
        "AUTO_DECLINE_SCORE=70\nQUARANTINE_ENABLED=true\nTZ_OFFSET=0\n",
        encoding="utf-8",
    )
    cfg = Config.from_env(env={}, dotenv_path=str(env_file))
    assert cfg.bot_token == "123:abc"
    assert cfg.guard_chat_id == -100123
    assert cfg.admin_chat_id == 42
    assert cfg.auto_decline_score == 70
    assert cfg.quarantine_enabled is True
    assert cfg.tz_offset == 0
    assert cfg.personal_link_require_approval is True


def test_config_missing_token_exits():
    try:
        Config.from_env(env={}, dotenv_path="/nonexistent/.env")
    except SystemExit as e:
        assert "BOT_TOKEN" in str(e)
    else:
        raise AssertionError("应当 SystemExit")


def test_build_application_registers_handlers(tmp_path):
    cfg = Config(
        bot_token="123456789:" + "A" * 35,
        guard_chat_id=-1001234567890,
        admin_chat_id=1,
        db_path=str(tmp_path / "test.db"),
    )
    app = build_application(cfg)
    try:
        assert "service" in app.bot_data and "cfg" in app.bot_data and "db" in app.bot_data
        # 入群申请 + 成员变动 + 16 个命令 + 1 个回调 = 19 个处理器
        assert len(app.handlers[0]) >= 19
        assert set(ALLOWED_UPDATES) == {"message", "callback_query", "chat_member", "chat_join_request"}
    finally:
        app.bot_data["db"].close()
