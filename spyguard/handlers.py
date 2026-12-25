# -*- coding: utf-8 -*-
"""Telegram 更新路由与命令实现（python-telegram-bot v22）。"""
from __future__ import annotations

import logging

from telegram.constants import ChatType
from telegram.ext import (
    CallbackQueryHandler,
    ChatJoinRequestHandler,
    ChatMemberHandler,
    CommandHandler,
)

from . import formatting as F

logger = logging.getLogger(__name__)

MEMBER_START = """👋 我是本群的入群审批与溯源机器人。

如果你是群成员：
• 私聊我发送 /mylink，领取你的「个人专属邀请链接」。
  这条链接只属于你——以后任何人通过它申请进群，管理员都能看到持有人是你。
• 群暂时关闭了公开链接，想拉朋友进群请让对方走你的专属链接（仍需管理员审批）。
• 不要把链接贴到公开地方；被滥用时管理员可以单独撤销你的链接。

发送 /help 查看全部命令。"""

OWNER_START = """👋 群主 / 管理员你好。

第一次使用请按这个顺序检查：
1) 在群里或私聊发送 /id，拿到群 chat_id 和你的 user_id；
2) 在 .env 里填好 GUARD_CHAT_ID（受保护的群）和 ADMIN_CHAT_ID（你的私聊 ID，用来接收审批卡片）；
3) 把我设为群管理员并勾选：邀请用户（管理入群申请）、删除消息、封禁用户；
4) 在 Telegram 群设置里打开「Approve new members / 需管理员批准」，并撤销所有旧的公共邀请链接、处理公开 @username 入口（详见 docs/操作清单.md）。

常用命令：
/pending — 待审批申请（带批准/拒绝按钮）
/whois <user_id> — 用户档案与来源
/links — 个人专属链接统计
/stats — 总览
/help — 全部命令"""

HELP_TEXT = """📖 命令一览

【群成员】
/mylink — 私聊我领取你的个人专属邀请链接（每人唯一；通过它进群的人记在你名下）
/id — 查看当前 chat_id / 你的 user_id

【管理员】（群管理员，或 .env 里 ADMIN_CHAT_ID 对应的账号）
/pending — 待审批的入群申请（内联按钮一键批准 / 拒绝）
/approve <user_id> — 批准申请（也可以「回复」某人的消息发 /approve）
/decline <user_id> — 拒绝申请
/whois <user_id> — 用户档案：来源、历史申请、进退群记录、名下链接
/recent [n] — 最近成员事件（默认 10 条）
/links — 所有个人专属链接及其使用/可疑统计
/issue <user_id> — 给成员生成专属链接（群聊里不贴链接，会尝试私信 TA）
/revoke <user_id> — 撤销某人的专属链接
/blacklist <user_id> [原因] — 加黑名单 + 封禁（也可回复消息）
/unblacklist <user_id> — 解除黑名单 + 解封
/stats — 统计总览
/export — 导出 SQLite 全部表为 CSV 压缩包
/help — 本帮助"""


def _svc(context):
    return context.application.bot_data["service"]


def _cfg(context):
    return context.application.bot_data["cfg"]


def _guard_numeric_chat(update, context) -> int | None:
    cfg = _cfg(context)
    g = cfg.guard_chat_id
    if isinstance(g, int):
        return g
    if g is not None and str(g).lstrip("-").isdigit():
        return int(g)
    chat = update.effective_chat
    if chat is not None and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        return chat.id
    return None


def _target_user_id(update, args: list[str]) -> tuple[int | None, str]:
    """返回 (user_id, 剩余文本)。支持数字参数或「回复某人的消息」。"""
    msg = update.effective_message
    if args and str(args[0]).lstrip("-").isdigit():
        return int(args[0]), " ".join(args[1:])
    if (
        msg is not None
        and msg.reply_to_message is not None
        and msg.reply_to_message.from_user is not None
    ):
        return msg.reply_to_message.from_user.id, " ".join(args)
    return None, " ".join(args)


async def _is_admin(update, context) -> bool:
    cfg = _cfg(context)
    user = update.effective_user
    if user is None:
        return False
    if cfg.admin_chat_id is not None and str(user.id) == str(cfg.admin_chat_id):
        return True
    chat = update.effective_chat
    if chat is not None and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            m = await context.bot.get_chat_member(chat.id, user.id)
            return m.status in ("creator", "administrator")
        except Exception:
            return False
    return False


async def _is_admin_for_chat(bot, cfg, chat_id, user_id) -> bool:
    if cfg.admin_chat_id is not None and str(user_id) == str(cfg.admin_chat_id):
        return True
    try:
        m = await bot.get_chat_member(chat_id, user_id)
        return m.status in ("creator", "administrator")
    except Exception:
        return False


def _truncate(text: str, limit: int = 3800) -> str:
    return text if len(text) <= limit else text[:limit] + "\n…（已截断）"


# ---------------------------------------------------------------- 事件
async def on_join_request(update, context) -> None:
    jr = update.chat_join_request
    if jr is None:
        return
    try:
        await _svc(context).on_join_request(jr)
    except Exception:
        logger.exception("处理入群申请出错")


async def on_chat_member(update, context) -> None:
    cm = update.chat_member
    if cm is None:
        return
    try:
        await _svc(context).on_chat_member(cm)
    except Exception:
        logger.exception("处理成员变动出错")


async def on_error(update, context) -> None:
    logger.error("处理更新出错", exc_info=context.error)
    cfg = context.application.bot_data.get("cfg")
    if cfg is not None and cfg.admin_chat_id is not None:
        try:
            await context.bot.send_message(
                chat_id=cfg.admin_chat_id,
                text=f"⚠️ 机器人内部错误：{type(context.error).__name__}: {str(context.error)[:300]}",
            )
        except Exception:
            pass


# ---------------------------------------------------------------- 基础命令
async def cmd_start(update, context) -> None:
    user = update.effective_user
    chat = update.effective_chat
    cfg = _cfg(context)
    if chat is None:
        return
    is_owner = cfg.admin_chat_id is not None and str(user.id) == str(cfg.admin_chat_id)
    if chat.type == ChatType.PRIVATE:
        await update.effective_message.reply_text(OWNER_START if is_owner else MEMBER_START)
    else:
        await update.effective_message.reply_text(
            "我是本群的入群审批与溯源机器人。请私聊我发送 /start 查看用法；"
            "群成员请在私聊里发送 /mylink 领取专属邀请链接。"
        )


async def cmd_help(update, context) -> None:
    await update.effective_message.reply_text(HELP_TEXT)


async def cmd_id(update, context) -> None:
    chat = update.effective_chat
    user = update.effective_user
    cfg = _cfg(context)
    lines = [
        f"chat_id: {chat.id if chat else '-'}",
        f"your_id: {user.id if user else '-'}",
    ]
    if chat is not None:
        lines.append(f"chat_type: {chat.type}")
    lines.append(f"GUARD_CHAT_ID 配置: {cfg.guard_chat_id}")
    lines.append(f"ADMIN_CHAT_ID 配置: {cfg.admin_chat_id}")
    await update.effective_message.reply_text("\n".join(lines))


# ---------------------------------------------------------------- 成员命令
async def cmd_mylink(update, context) -> None:
    msg = update.effective_message
    chat = update.effective_chat
    user = update.effective_user
    cfg = _cfg(context)
    svc = _svc(context)
    if chat is None or chat.type != ChatType.PRIVATE:
        await msg.reply_text("请私聊我发送 /mylink 领取你的专属链接（链接不要发在群里）。")
        return
    if cfg.guard_chat_id is None:
        await msg.reply_text("机器人还没有配置 GUARD_CHAT_ID，请联系群主。")
        return
    try:
        m = await context.bot.get_chat_member(cfg.guard_chat_id, user.id)
        is_member = m.status in ("creator", "administrator", "member") or (
            m.status == "restricted" and bool(getattr(m, "is_member", False))
        )
    except Exception as e:
        await msg.reply_text(f"无法确认你的群成员身份：{e}")
        return
    if not is_member:
        await msg.reply_text("你不在受保护的群里，无法领取专属链接。")
        return
    res = await svc.get_or_create_personal_link(user.id)
    if not res.get("ok"):
        await msg.reply_text(f"创建邀请链接失败：{res.get('error')}")
        return
    note = "" if res.get("created") else "\n（你已有专属链接，直接复用）"
    await msg.reply_text(F.personal_link_message(res["link"]) + note)


# ---------------------------------------------------------------- 管理员命令
async def cmd_pending(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    svc = _svc(context)
    chat_id = _guard_numeric_chat(update, context)
    rows = svc.pending(chat_id, limit=10)
    if not rows:
        await update.effective_message.reply_text("✅ 当前没有待审批的入群申请。")
        return
    lines = [f"⏳ 待审批入群申请（{len(rows)} 条，按可疑度排序）："]
    for r in rows:
        user = svc.db.get_user(r["user_id"]) or {}
        uname = f"@{user['username']}" if user.get("username") else "无用户名"
        extra = f"（{r['link_name']}）" if r.get("link_name") else ""
        lines.append(
            f"\n#{r['id']} · 可疑度 {r['score']}/100 · {uname} · ID {r['user_id']}\n"
            f"   来源：{F.SOURCE_LABEL.get(r['source'], r['source'])}{extra}"
        )
    await update.effective_message.reply_text(
        _truncate("\n".join(lines)), reply_markup=F.pending_list_keyboard(rows)
    )


async def _decide_command(update, context, action: str) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    chat_id = _guard_numeric_chat(update, context)
    if chat_id is None:
        await update.effective_message.reply_text("未配置 GUARD_CHAT_ID（或不在群里）。")
        return
    uid, _ = _target_user_id(update, context.args or [])
    if uid is None:
        cmd = "approve" if action == "approve" else "decline"
        await update.effective_message.reply_text(
            f"用法：/{cmd} <user_id>，或回复某人的消息发送 /{cmd}"
        )
        return
    res = await _svc(context).decide_by_user(chat_id, uid, action, update.effective_user.id)
    if res.get("ok"):
        row = res["row"]
        label = "✅ 已批准" if action == "approve" else "❌ 已拒绝"
        await update.effective_message.reply_text(
            f"{label}：申请 #{row['id']}，用户 ID {row['user_id']}"
        )
    else:
        await update.effective_message.reply_text(f"⚠️ {res.get('error')}")


async def cmd_approve(update, context) -> None:
    await _decide_command(update, context, "approve")


async def cmd_decline(update, context) -> None:
    await _decide_command(update, context, "decline")


async def cmd_whois(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    uid, _ = _target_user_id(update, context.args or [])
    if uid is None:
        await update.effective_message.reply_text(
            "用法：/whois <user_id>，或回复某人的消息发送 /whois"
        )
        return
    cfg = _cfg(context)
    data = _svc(context).whois(uid)
    await update.effective_message.reply_text(
        _truncate(F.whois_card(data, cfg.tz_offset))
    )


async def cmd_recent(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    svc = _svc(context)
    cfg = _cfg(context)
    args = context.args or []
    n = int(args[0]) if args and str(args[0]).isdigit() else 10
    n = max(1, min(n, 30))
    events = svc.recent_events(_guard_numeric_chat(update, context), n)
    if not events:
        await update.effective_message.reply_text("暂无成员事件记录。")
        return
    lines = [f"🚪 最近 {len(events)} 条成员事件："]
    for ev in events:
        user = svc.db.get_user(ev["user_id"]) or {}
        uname = f"@{user['username']}" if user.get("username") else "无用户名"
        link = f"（{ev['link_name']}）" if ev.get("link_name") else ""
        lines.append(
            f"{F.fmt_time(ev['date'], cfg.tz_offset)} "
            f"{F.EVENT_LABEL.get(ev['kind'], ev['kind'])} · {uname} (ID {ev['user_id']}) · "
            f"分数 {ev.get('score', 0)} · {F.SOURCE_LABEL.get(ev.get('source') or '', ev.get('source') or '-')}{link}"
        )
    await update.effective_message.reply_text(_truncate("\n".join(lines)))


async def cmd_links(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    svc = _svc(context)
    links = svc.invite_links(_guard_numeric_chat(update, context))
    if not links:
        await update.effective_message.reply_text(
            "还没有成员领取专属链接（成员私聊机器人发送 /mylink 即可生成）。"
        )
        return
    lines = ["🔗 个人专属链接（来源水印）："]
    for lk in links[:30]:
        owner = svc.db.get_user(lk["owner_user_id"]) or {}
        uname = f"@{owner['username']}" if owner.get("username") else f"ID {lk['owner_user_id']}"
        state = "已撤销" if lk.get("revoked_at") else "有效"
        lines.append(
            f"\n{lk.get('name')} · {uname} · {state}\n"
            f"   申请 {lk.get('join_requests', 0)} ｜ 入群 {lk.get('joins', 0)} ｜ 可疑 {lk.get('suspicious', 0)}"
        )
    await update.effective_message.reply_text(_truncate("\n".join(lines)))


async def cmd_issue(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    uid, _ = _target_user_id(update, context.args or [])
    if uid is None:
        await update.effective_message.reply_text(
            "用法：/issue <user_id>，或回复某人的消息发送 /issue"
        )
        return
    svc = _svc(context)
    res = await svc.get_or_create_personal_link(uid)
    if not res.get("ok"):
        await update.effective_message.reply_text(f"生成失败：{res.get('error')}")
        return
    note = "" if res.get("created") else "（已存在，直接复用）"
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.effective_message.reply_text(
            f"已为 ID {uid} 生成专属链接 {note}：\n{res['link']}"
        )
        return
    # 群聊里不要公开贴链接
    try:
        await context.bot.send_message(chat_id=uid, text=F.personal_link_dm(res["link"]))
        await update.effective_message.reply_text(f"✅ 已把专属链接私信给 ID {uid} {note}")
    except Exception:
        await update.effective_message.reply_text(
            f"该成员（ID {uid}）还没有私聊过机器人，Telegram 不允许机器人主动私信。"
            "请让 TA 私聊我发送 /mylink 领取。"
        )


async def cmd_revoke(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    uid, _ = _target_user_id(update, context.args or [])
    if uid is None:
        await update.effective_message.reply_text(
            "用法：/revoke <user_id>，或回复某人的消息发送 /revoke"
        )
        return
    res = await _svc(context).revoke_personal_links(uid)
    if res.get("ok"):
        extra = f"（{len(res['errors'])} 条失败）" if res.get("errors") else ""
        await update.effective_message.reply_text(
            f"✅ 已撤销 ID {uid} 的 {res['revoked']} 条专属链接{extra}"
        )
    else:
        await update.effective_message.reply_text(
            f"⚠️ {res.get('error') or '；'.join(res.get('errors', []))}"
        )


async def cmd_blacklist(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    uid, rest = _target_user_id(update, context.args or [])
    if uid is None:
        await update.effective_message.reply_text(
            "用法：/blacklist <user_id> [原因]，或回复某人的消息发送 /blacklist [原因]"
        )
        return
    reason = rest.strip() or "管理员手动封禁"
    res = await _svc(context).blacklist(uid, reason, update.effective_user.id)
    if res.get("ok"):
        await update.effective_message.reply_text(
            f"🚫 已将 ID {uid} 加入黑名单并封禁。\n原因：{reason}"
        )
    else:
        await update.effective_message.reply_text(
            f"已写入黑名单，但封禁失败：{'；'.join(res.get('errors', []))}"
        )


async def cmd_unblacklist(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    uid, _ = _target_user_id(update, context.args or [])
    if uid is None:
        await update.effective_message.reply_text("用法：/unblacklist <user_id>")
        return
    res = await _svc(context).unblacklist(uid)
    if res.get("ok"):
        await update.effective_message.reply_text(f"✅ 已解除 ID {uid} 的黑名单并解封。")
    else:
        await update.effective_message.reply_text(
            f"已从黑名单移除，但解封失败：{'；'.join(res.get('errors', []))}"
        )


async def cmd_stats(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    st = _svc(context).stats(_guard_numeric_chat(update, context))
    await update.effective_message.reply_text(F.stats_text(st))


async def cmd_export(update, context) -> None:
    if not await _is_admin(update, context):
        await update.effective_message.reply_text("只有群管理员可以使用这个命令。")
        return
    data = _svc(context).db.export_zip()
    await context.bot.send_document(
        chat_id=update.effective_chat.id,
        document=data,
        filename="spyguard_export.zip",
        caption="📦 数据库导出（CSV 压缩包）",
    )


# ---------------------------------------------------------------- 回调按钮
async def on_callback(update, context) -> None:
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""
    parts = data.split(":")
    if len(parts) != 2 or not parts[1].isdigit():
        await query.answer()
        return
    kind, rid = parts[0], int(parts[1])
    svc = _svc(context)
    cfg = _cfg(context)
    user = query.from_user
    msg = query.message

    if kind == "verify":
        chat_id = msg.chat.id if msg is not None else _guard_numeric_chat(update, context)
        res = await svc.handle_verify(chat_id, rid, user.id)
        if res.get("ok"):
            await query.answer("✅ 验证通过")
        else:
            await query.answer(res.get("error", "验证失败"), show_alert=True)
        return

    if kind in ("approve", "decline"):
        row = svc.db.get_join_request(rid)
        if row is None:
            await query.answer("找不到该申请", show_alert=True)
            return
        if not await _is_admin_for_chat(context.bot, cfg, row["chat_id"], user.id):
            await query.answer("只有群管理员可以操作", show_alert=True)
            return
        action = "approve" if kind == "approve" else "decline"
        res = await svc.decide(rid, action, user.id)
        if res.get("ok"):
            label = "✅ 已批准" if action == "approve" else "❌ 已拒绝"
            await query.answer(label)
            try:
                await query.edit_message_text(
                    text=((msg.text if msg else "") + f"\n\n{label} · 操作人 {user.id}")[:4096],
                    reply_markup=None,
                )
            except Exception:
                pass
        else:
            err = res.get("error", "操作失败")
            await query.answer(err[:200], show_alert=True)
            try:
                await query.edit_message_text(
                    text=((msg.text if msg else "") + f"\n\n⚠️ {err}")[:4096],
                    reply_markup=None,
                )
            except Exception:
                pass
        return

    if kind == "whois":
        allowed = False
        if cfg.admin_chat_id is not None and str(user.id) == str(cfg.admin_chat_id):
            allowed = True
        else:
            gid = _guard_numeric_chat(update, context)
            if gid is not None:
                allowed = await _is_admin_for_chat(context.bot, cfg, gid, user.id)
        if not allowed:
            await query.answer("只有群管理员可以查看", show_alert=True)
            return
        await query.answer()
        text = _truncate(F.whois_card(svc.whois(rid), cfg.tz_offset))
        if msg is not None:
            try:
                await msg.reply_text(text)
            except Exception:
                pass
        return

    await query.answer()


# ---------------------------------------------------------------- 注册
def register(app) -> None:
    app.add_handler(ChatJoinRequestHandler(on_join_request))
    app.add_handler(
        ChatMemberHandler(on_chat_member, chat_member_types=ChatMemberHandler.CHAT_MEMBER)
    )
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("mylink", cmd_mylink))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("decline", cmd_decline))
    app.add_handler(CommandHandler("whois", cmd_whois))
    app.add_handler(CommandHandler("recent", cmd_recent))
    app.add_handler(CommandHandler("links", cmd_links))
    app.add_handler(CommandHandler("issue", cmd_issue))
    app.add_handler(CommandHandler("revoke", cmd_revoke))
    app.add_handler(CommandHandler("blacklist", cmd_blacklist))
    app.add_handler(CommandHandler("unblacklist", cmd_unblacklist))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("export", cmd_export))
    app.add_handler(
        CallbackQueryHandler(on_callback, pattern=r"^(approve|decline|whois|verify):\d+$")
    )
    app.add_error_handler(on_error)
