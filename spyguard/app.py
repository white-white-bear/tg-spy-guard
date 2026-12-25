# -*- coding: utf-8 -*-
"""组装 Application 并启动长轮询。"""
from __future__ import annotations

import asyncio
import logging

from telegram.ext import Application

from . import handlers
from .config import Config
from .db import Database
from .service import GuardService

logger = logging.getLogger(__name__)

ALLOWED_UPDATES = ["message", "callback_query", "chat_member", "chat_join_request"]


async def _post_init(application: Application) -> None:
    cfg: Config = application.bot_data["cfg"]
    try:
        me = await application.bot.get_me()
        application.bot_data["bot_username"] = me.username
        logger.info("机器人 @%s 已启动", me.username)
        if cfg.admin_chat_id is not None:
            await application.bot.send_message(
                chat_id=cfg.admin_chat_id,
                text=(
                    "🛡 tg-spy-guard 已启动。\n"
                    f"受保护群：{cfg.guard_chat_id or '（未配置 GUARD_CHAT_ID）'}\n"
                    f"自动拒绝分数：{cfg.auto_decline_score}\n"
                    "发送 /pending 查看待审批申请。"
                ),
            )
    except Exception:
        logger.warning("启动通知失败（不影响运行）", exc_info=True)

    if cfg.quarantine_enabled:
        async def _sweep_loop() -> None:
            svc = application.bot_data["service"]
            while True:
                await asyncio.sleep(20)
                try:
                    await svc.sweep_quarantines()
                except Exception:
                    logger.exception("quarantine sweep 失败")

        application.bot_data["sweep_task"] = asyncio.create_task(_sweep_loop())


async def _post_shutdown(application: Application) -> None:
    task = application.bot_data.get("sweep_task")
    if task is not None:
        task.cancel()
    db = application.bot_data.get("db")
    if db is not None:
        db.close()


def build_application(cfg: Config) -> Application:
    db = Database(cfg.db_path)
    app = (
        Application.builder()
        .token(cfg.bot_token)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )
    service = GuardService(app.bot, db, cfg)
    app.bot_data["service"] = service
    app.bot_data["cfg"] = cfg
    app.bot_data["db"] = db
    handlers.register(app)
    return app


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    cfg = Config.from_env()
    if cfg.guard_chat_id is None:
        logger.warning("未配置 GUARD_CHAT_ID：/mylink 与封禁功能不可用")
    if cfg.admin_chat_id is None:
        logger.warning("未配置 ADMIN_CHAT_ID：不会推送审批卡片，收不到入群通知")
    else:
        logger.info("请用 Telegram 账号 %s 私聊机器人发送 /start", cfg.admin_chat_id)
    app = build_application(cfg)
    logger.info("tg-spy-guard 启动（长轮询）…")
    app.run_polling(allowed_updates=ALLOWED_UPDATES)
