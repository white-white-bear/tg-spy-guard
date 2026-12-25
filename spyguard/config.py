# -*- coding: utf-8 -*-
"""配置：环境变量 + 可选 .env 文件（不依赖第三方库）。"""
from __future__ import annotations

import os
from dataclasses import dataclass


def _read_dotenv(path: str = ".env") -> dict:
    """读取 .env 里的 KEY=VALUE，返回 dict。"""
    values: dict[str, str] = {}
    if not path or not os.path.exists(path):
        return values
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key:
                    values[key] = value
    except OSError:
        pass
    return values


def _chat_id(raw):
    """群/频道 ID 可以是数字（如 -1001234567890），也可以是 @username。"""
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return raw


def _bool(raw, default: bool = False) -> bool:
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def _int(raw, default: int) -> int:
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return default


@dataclass
class Config:
    bot_token: str
    guard_chat_id: int | str | None = None   # 受保护的群（强烈建议填数字 ID）
    admin_chat_id: int | str | None = None   # 群主的私聊 ID：接收审批卡片 + 私聊执行管理员命令
    log_chat_id: int | str | None = None     # 可选：审计日志频道/群
    db_path: str = "data/spyguard.db"
    auto_decline_score: int = 80             # 可疑度 >= 此值自动拒绝（101 = 关闭自动拒绝）
    personal_link_require_approval: bool = True
    quarantine_enabled: bool = False         # 新成员禁言 + 按钮验证（可选）
    quarantine_minutes: int = 10
    tz_offset: int = 8                       # 时间显示用 UTC+8

    @classmethod
    def from_env(cls, env=None, dotenv_path: str = ".env") -> "Config":
        merged = _read_dotenv(dotenv_path)
        merged.update(os.environ)   # 进程环境变量优先于 .env
        if env is not None:
            merged.update(env)      # 显式传入的 env 优先级最高
        env = merged
        token = (env.get("BOT_TOKEN") or "").strip()
        if not token:
            raise SystemExit(
                "缺少环境变量 BOT_TOKEN。\n"
                "请先在 Telegram 里找 @BotFather 创建机器人（/newbot），"
                "把拿到的 token 写进 .env：\n  BOT_TOKEN=123456:ABC-..."
            )
        return cls(
            bot_token=token,
            guard_chat_id=_chat_id(env.get("GUARD_CHAT_ID")),
            admin_chat_id=_chat_id(env.get("ADMIN_CHAT_ID")),
            log_chat_id=_chat_id(env.get("LOG_CHAT_ID")),
            db_path=(env.get("DB_PATH") or "data/spyguard.db").strip(),
            auto_decline_score=_int(env.get("AUTO_DECLINE_SCORE"), 80),
            personal_link_require_approval=_bool(
                env.get("PERSONAL_LINK_REQUIRE_APPROVAL"), True
            ),
            quarantine_enabled=_bool(env.get("QUARANTINE_ENABLED"), False),
            quarantine_minutes=_int(env.get("QUARANTINE_MINUTES"), 10),
            tz_offset=_int(env.get("TZ_OFFSET"), 8),
        )
