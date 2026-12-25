# -*- coding: utf-8 -*-
"""纯文本卡片渲染 + 内联键盘。所有消息都用纯文本（不开启 parse_mode），避免用户名/Bio 里的符号把消息解析坏。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .scoring import level_of

STATUS_LABEL = {
    "pending": "待审批",
    "approved": "已批准",
    "declined": "已拒绝",
    "auto_declined": "自动拒绝",
    "handled_outside": "已在客户端处理",
    "expired": "已过期",
    "member": "在群",
    "left": "已退群",
    "banned": "已封禁",
    "applicant": "申请人",
    "unknown": "未知",
}

EVENT_LABEL = {
    "join": "入群",
    "leave": "退群",
    "banned": "被封禁/移出",
    "unbanned": "解封",
}

SOURCE_LABEL = {
    "personal_link": "个人专属链接",
    "legacy_link": "非个人链接（旧公共链接）",
    "public_username": "无来源链接（公开用户名/直接加入）",
    "added_by_admin": "管理员拉入",
    "unknown": "未知",
}


def fmt_time(ts, tz_offset: int = 8) -> str:
    try:
        dt = datetime.fromtimestamp(int(ts), timezone(timedelta(hours=tz_offset)))
        return dt.strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OSError, OverflowError):
        return "-"


def display_user(user: dict | None, user_id: int | None = None) -> str:
    user = user or {}
    uid = user.get("user_id") or user_id
    name = " ".join(x for x in (user.get("first_name"), user.get("last_name")) if x).strip()
    if not name:
        name = f"用户{uid}"
    uname = f"@{user['username']}" if user.get("username") else "（无用户名）"
    return f"{name} {uname} · ID {uid}"


def display_owner(owner: dict | None, owner_id: int | None = None) -> str:
    if owner:
        uname = f"@{owner['username']}" if owner.get("username") else display_user(owner)
        return f"{uname}（ID {owner.get('user_id')}）"
    if owner_id:
        return f"ID {owner_id}"
    return "未知"


def display_source(
    source: str | None,
    link_name: str | None = None,
    link_url: str | None = None,
    link_owner_id: int | None = None,
    owner: dict | None = None,
) -> str:
    source = source or "unknown"
    if source == "personal_link":
        extra = f"，链接名 {link_name}" if link_name else ""
        return f"个人专属链接 → 持有人 {display_owner(owner, link_owner_id)}{extra}"
    if source == "legacy_link":
        bits = []
        if link_name:
            bits.append(f"链接名「{link_name}」")
        if link_url:
            bits.append(link_url)
        tail = "，".join(bits) if bits else "无名称"
        return f"非个人链接（旧公共链接 / 他人创建的链接：{tail}）"
    if source == "public_username":
        return "无来源链接（公开 @username 或直接加入）"
    if source == "added_by_admin":
        return "管理员直接拉入"
    return "来源未知"


def reasons_lines(reasons: list | None, empty: str = "  （无风险项）") -> str:
    if not reasons:
        return empty
    out = []
    for item in reasons:
        try:
            weight, text = item[0], item[1]
        except (IndexError, TypeError):
            out.append(f"  {item}")
            continue
        out.append(f"  ＋{weight} {text}")
    return "\n".join(out)


def bio_text(bio: str | None) -> str:
    if bio is None or not str(bio).strip():
        return "（空）"
    return str(bio).replace("\n", " ")[:200]


def pending_card(req: dict, user: dict | None, owner: dict | None = None,
                 tz_offset: int = 8) -> str:
    return "\n".join([
        f"🛡 入群申请 #{req['id']} · 可疑度 {req['score']}/100（{level_of(req['score'])}）",
        f"👤 {display_user(user, req.get('user_id'))}",
        f"📝 Bio：{bio_text(req.get('bio'))}",
        "🔗 来源：" + display_source(
            req.get("source"), req.get("link_name"), req.get("link_url"),
            req.get("link_owner_id"), owner,
        ),
        "🔎 风险项：",
        reasons_lines(req.get("reasons")),
        f"🕐 {fmt_time(req.get('date'), tz_offset)}",
    ])


def join_card(ev: dict, user: dict | None, owner: dict | None = None,
              tz_offset: int = 8) -> str:
    return "\n".join([
        f"🚪 入群记录 · 可疑度 {ev.get('score', 0)}/100（{level_of(ev.get('score', 0))}）",
        f"👤 {display_user(user, ev.get('user_id'))}",
        "🔗 来源：" + display_source(
            ev.get("source"), ev.get("link_name"), ev.get("link_url"),
            ev.get("link_owner_id"), owner,
        ),
        "🔎 风险项：",
        reasons_lines(ev.get("reasons")),
        f"🕐 {fmt_time(ev.get('date'), tz_offset)}",
    ])


def whois_card(data: dict, tz_offset: int = 8) -> str:
    user = data.get("user") or {}
    uid = user.get("user_id") or data.get("user_id")
    lines = ["🔎 用户档案", f"👤 {display_user(user, uid)}"]
    window = user.get("id_window")
    if window:
        lines.append(f"🆔 ID 号段预估注册窗口：{window}")
    lines.append(f"⭐ 可疑度：{user.get('score', 0)}/100（{level_of(user.get('score', 0))}）")
    status = STATUS_LABEL.get(user.get("status", "unknown"), user.get("status", "unknown"))
    bl = "是" if data.get("blacklisted") else "否"
    lines.append(f"📌 状态：{status} ｜ 黑名单：{bl}")
    if user.get("id_window"):
        pass
    lines.append(f"📝 Bio：{bio_text(user.get('bio'))}")

    reqs = data.get("requests") or []
    lines.append("")
    lines.append(f"🗂 最近入群申请（{len(reqs)} 条）：")
    if not reqs:
        lines.append("  （无）")
    for r in reqs[:5]:
        lines.append(
            f"  #{r['id']} {fmt_time(r['date'], tz_offset)} "
            f"{STATUS_LABEL.get(r['status'], r['status'])} ｜ "
            f"{SOURCE_LABEL.get(r['source'], r['source'])} ｜ 分数 {r['score']}"
        )

    events = data.get("events") or []
    lines.append("")
    lines.append(f"🚪 最近事件（{len(events)} 条）：")
    if not events:
        lines.append("  （无）")
    for ev in events[:5]:
        lines.append(
            f"  {fmt_time(ev['date'], tz_offset)} {EVENT_LABEL.get(ev['kind'], ev['kind'])} ｜ "
            f"{SOURCE_LABEL.get(ev.get('source') or '', ev.get('source') or '-')} ｜ "
            f"分数 {ev.get('score', 0)}"
        )

    links = data.get("links") or []
    if links:
        lines.append("")
        lines.append("🔗 名下专属链接：")
        for lk in links[:5]:
            state = "已撤销" if lk.get("revoked_at") else "有效"
            lines.append(
                f"  {lk.get('name')} ｜ {state} ｜ 申请 {lk.get('join_requests', 0)} "
                f"入群 {lk.get('joins', 0)} 可疑 {lk.get('suspicious', 0)}"
            )
    return "\n".join(lines)


def stats_text(st: dict) -> str:
    return "\n".join([
        "📊 统计",
        f"👥 用户档案：{st.get('users', 0)}",
        f"⏳ 待审批：{st.get('pending', 0)}",
        f"📨 申请总数：{st.get('requests', 0)}（批准 {st.get('approved', 0)} ｜ 拒绝 {st.get('declined', 0)}）",
        f"🚪 入群记录：{st.get('joins', 0)} ｜ 退群：{st.get('leaves', 0)}",
        f"⚠️ 高分申请（≥60）：{st.get('suspicious', 0)}",
        f"🚫 黑名单：{st.get('blacklist', 0)}",
        f"🔗 有效专属链接：{st.get('personal_links', 0)}",
        f"🔒 验证中：{st.get('quarantining', 0)}",
    ])


def pending_keyboard(rid: int, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ 批准", callback_data=f"approve:{rid}"),
        InlineKeyboardButton("❌ 拒绝", callback_data=f"decline:{rid}"),
        InlineKeyboardButton("🔎 详情", callback_data=f"whois:{user_id}"),
    ]])


def pending_list_keyboard(rows: list[dict]) -> InlineKeyboardMarkup:
    keyboard = []
    for r in rows:
        keyboard.append([
            InlineKeyboardButton(
                f"✅ 批准 #{r['id']}",
                callback_data=f"approve:{r['id']}",
            ),
            InlineKeyboardButton(
                f"❌ 拒绝 #{r['id']}",
                callback_data=f"decline:{r['id']}",
            ),
        ])
    return InlineKeyboardMarkup(keyboard) if keyboard else None


def verify_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ 我是真人，点此验证后发言", callback_data=f"verify:{user_id}"),
    ]])


def captcha_text(display_name: str, minutes: int) -> str:
    return (
        f"🛡 {display_name} 已加入本群。\n"
        f"为防广告，请本人在 {minutes} 分钟内点击下方按钮完成验证后才能发言，"
        f"否则将被移出。"
    )


def personal_link_message(link: str) -> str:
    return "\n".join([
        "🔗 你的个人专属邀请链接：",
        link,
        "",
        "说明：",
        "• 这条链接只属于你，任何人通过它进群都会记录在你名下。",
        "• 请只发给真正想邀请的人，不要贴到公开地方（被滥用时管理员可单独撤销你的链接）。",
        "• 新人进群仍需管理员审批。",
    ])


def personal_link_dm(link: str) -> str:
    return personal_link_message(link)
