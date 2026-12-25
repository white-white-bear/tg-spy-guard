# -*- coding: utf-8 -*-
import asyncio
import io
import zipfile
from datetime import datetime, timezone
from types import SimpleNamespace

from telegram import (
    Chat,
    ChatInviteLink,
    ChatJoinRequest,
    ChatMemberUpdated,
    ChatPermissions,
    User,
)

from spyguard.config import Config
from spyguard.db import Database
from spyguard.fakebot import FakeBot
from spyguard.service import GuardService

CHAT = Chat(id=-1001234567890, type="supergroup", title="测试群", username="pubgroup")
ADMIN = User(id=1, first_name="Owner", is_bot=False, username="owner")
BOT_USER = User(id=999, first_name="Guard", is_bot=True)
NOW = 1_798_000_000


def make_cfg(**kw):
    base = dict(bot_token="t", guard_chat_id=CHAT.id, admin_chat_id=ADMIN.id,
                db_path=":memory:")
    base.update(kw)
    return Config(**base)


def make_svc(has_photo=True, **kw):
    bot = FakeBot(has_photo=has_photo)
    db = Database(":memory:")
    svc = GuardService(bot, db, make_cfg(**kw), now_fn=lambda: NOW)
    return svc, bot, db


def user(uid, username=None, first="测试", **kw):
    return User(id=uid, first_name=first, is_bot=kw.pop("is_bot", False),
                username=username, **kw)


def legacy_link(name="old-public"):
    return ChatInviteLink(
        invite_link="https://t.me/+OLDpublic", creator=ADMIN,
        creates_join_request=False, is_primary=True, is_revoked=False, name=name,
    )


def jr(u, link=None, bio=None, ts=NOW):
    return ChatJoinRequest(
        chat=CHAT, from_user=u,
        date=datetime.fromtimestamp(ts, tz=timezone.utc),
        user_chat_id=u.id, bio=bio, invite_link=link,
    )


def m_left(u):
    return SimpleNamespace(status="left", user=u, is_member=False)


def m_in(u):
    return SimpleNamespace(status="member", user=u, is_member=True)


def m_banned(u):
    return SimpleNamespace(status="kicked", user=u, is_member=False)


def m_restricted(u, is_member=True):
    return SimpleNamespace(status="restricted", user=u, is_member=is_member)


def cm_update(u, old, new, link=None, via_join_request=None, actor=None, ts=NOW + 50):
    return ChatMemberUpdated(
        chat=CHAT, from_user=actor or u,
        date=datetime.fromtimestamp(ts, tz=timezone.utc),
        old_chat_member=old, new_chat_member=new,
        invite_link=link, via_join_request=via_join_request,
    )


def personal_link_for(svc, u):
    """帮测试用户建一条专属链接并返回 ChatInviteLink 对象。"""
    res = asyncio.run(svc.get_or_create_personal_link(u.id))
    assert res["ok"], res
    return ChatInviteLink(
        invite_link=res["link"], creator=BOT_USER,
        creates_join_request=True, is_primary=False, is_revoked=False, name=res["name"],
    )


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------- 入群申请
def test_join_request_via_personal_link_attributes_owner():
    svc, bot, db = make_svc()
    carol = user(234567890, "carol", "Carol")
    db.upsert_user(user_id=carol.id, ts=NOW, username="carol", first_name="Carol")
    plink = personal_link_for(svc, carol)
    dave = user(8700000001, "dave_friend", "Dave")

    r = run(svc.on_join_request(jr(dave, link=plink)))
    assert r["source"] == "personal_link"
    assert r["score"] == 15  # 只有 ID 号段 15 分
    row = db.list_pending(CHAT.id)[0]
    assert row["link_owner_id"] == carol.id and row["link_name"] == "u234567890"
    assert row["status"] == "pending"

    msg = bot.messages[-1]
    assert msg["chat_id"] == ADMIN.id
    assert "持有人 @carol" in msg["text"]
    assert "u234567890" in msg["text"]
    kb = msg["reply_markup"]
    callbacks = [b.callback_data for row_ in kb.inline_keyboard for b in row_]
    assert callbacks == [f"approve:{row['id']}", f"decline:{row['id']}", f"whois:{dave.id}"]
    link_row = db.get_link_by_url(CHAT.id, plink.invite_link)
    assert link_row["join_requests"] == 1 and link_row["suspicious"] == 0


def test_join_request_via_legacy_link_and_auto_decline():
    svc, bot, db = make_svc(has_photo=False, auto_decline_score=60)
    scammer = user(8_712_345_678, None, "福利专员")
    r = run(svc.on_join_request(jr(scammer, link=legacy_link(), bio="加群领福利 t.me/spam")))
    assert r["score"] == 63 and r["level"] == "高"
    assert r["auto_declined"] is True
    assert "decline_chat_join_request" in bot.call_names()
    row = db.get_join_request(r["request_id"])
    assert row["status"] == "auto_declined"
    assert "自动拒绝" in bot.messages[-1]["text"]


def test_join_request_without_link_is_public_username():
    svc, bot, db = make_svc()
    old = user(123456789, "olduser", "Old")
    r = run(svc.on_join_request(jr(old, link=None)))
    assert r["source"] == "public_username"
    assert r["score"] == 10
    assert "公开 @username" in bot.messages[-1]["text"]


def test_auto_decline_blacklisted_and_bot():
    svc, bot, db = make_svc()
    db.add_blacklist(555, "spam", 1, 1)  # 即使 Telegram 上已被封禁，仍会进申请队列（边界情况）
    r = run(svc.on_join_request(jr(user(555, "bad", "Bad"))))
    assert r["auto_declined"] is True
    assert db.get_join_request(r["request_id"])["status"] == "auto_declined"

    r2 = run(svc.on_join_request(jr(user(777, "botuser", "Bot", is_bot=True))))
    assert r2["auto_declined"] is True


def test_prior_declines_and_leaves_feed_scoring():
    svc, bot, db = make_svc()
    u = user(500000, "repeat", "Repeat")
    r1 = run(svc.on_join_request(jr(u, link=legacy_link())))
    run(svc.decide(r1["request_id"], "decline", ADMIN.id))
    db.add_event(chat_id=CHAT.id, user_id=u.id, date=NOW, kind="leave")
    r2 = run(svc.on_join_request(jr(u, link=legacy_link(), ts=NOW + 10)))
    reasons = " ".join(t for _, t in db.get_join_request(r2["request_id"])["reasons"])
    assert "曾被拒绝 1 次" in reasons and "进退群 1 次" in reasons
    assert r2["score"] == 15 + 15 + 8  # legacy + 拒绝 + 退群；ID 老号、有用户名/头像


def test_bio_duplicate_of_banned_gets_flagged():
    svc, bot, db = make_svc()
    bad = user(600000, "badguy", "BadGuy")
    run(svc.on_join_request(jr(bad, link=legacy_link(), bio="统一引流话术")))
    run(svc.blacklist(bad.id, "spam", ADMIN.id))
    new = user(700000, "newguy", "NewGuy")
    r = run(svc.on_join_request(jr(new, link=legacy_link(), bio="统一引流话术")))
    row = db.get_join_request(r["request_id"])
    assert any("已封禁账号" in t for _, t in row["reasons"])
    assert r["score"] == 15 + 15 + 25


def test_guard_chat_filter_ignores_other_chats():
    svc, bot, db = make_svc(guard_chat_id=-100999)
    r = run(svc.on_join_request(jr(user(123, "x", "X"), link=legacy_link())))
    assert r is None
    assert db.list_pending() == []


# ---------------------------------------------------------------- 审批
def test_decide_approve_then_already_handled():
    svc, bot, db = make_svc()
    u = user(123456789, "alice", "Alice")
    r = run(svc.on_join_request(jr(u, link=legacy_link())))
    res = run(svc.decide(r["request_id"], "approve", ADMIN.id))
    assert res["ok"] is True
    assert bot.calls_of("approve_chat_join_request")[0]["user_id"] == u.id
    row = db.get_join_request(r["request_id"])
    assert row["status"] == "approved" and row["decided_by"] == ADMIN.id

    again = run(svc.decide(r["request_id"], "approve", ADMIN.id))
    assert again["ok"] is False and "已处理" in again["error"]


def test_decide_api_error_marks_handled_outside():
    svc, bot, db = make_svc()
    u = user(123456789, "alice", "Alice")
    r = run(svc.on_join_request(jr(u, link=legacy_link())))
    bot.fail_methods.add("decline_chat_join_request")
    res = run(svc.decide(r["request_id"], "decline", ADMIN.id))
    assert res["ok"] is False
    assert db.get_join_request(r["request_id"])["status"] == "handled_outside"


def test_decide_by_user():
    svc, bot, db = make_svc()
    u = user(123456789, "alice", "Alice")
    r = run(svc.on_join_request(jr(u, link=legacy_link())))
    res = run(svc.decide_by_user(CHAT.id, u.id, "decline", ADMIN.id))
    assert res["ok"] is True
    assert db.get_join_request(r["request_id"])["status"] == "declined"
    missing = run(svc.decide_by_user(CHAT.id, 999999, "decline", ADMIN.id))
    assert missing["ok"] is False


# ---------------------------------------------------------------- 成员变动
def test_chat_member_join_reconciles_pending_and_inherits_source():
    svc, bot, db = make_svc()
    carol = user(234567890, "carol", "Carol")
    db.upsert_user(user_id=carol.id, ts=NOW, username="carol", first_name="Carol")
    plink = personal_link_for(svc, carol)
    dave = user(8700000001, "dave_friend", "Dave")
    r = run(svc.on_join_request(jr(dave, link=plink)))

    # 管理员直接在客户端点了同意：机器人收不到 decide，但会收到 chat_member join
    ev = run(svc.on_chat_member(cm_update(dave, m_left(dave), m_in(dave), link=None,
                                          via_join_request=True, ts=NOW + 50)))
    assert ev["kind"] == "join" and ev["source"] == "personal_link"
    assert ev["pending_reconciled"] is True
    assert db.get_join_request(r["request_id"])["status"] == "approved"
    event = db.list_recent_events(CHAT.id, 1)[0]
    assert event["link_owner_id"] == carol.id and event["link_name"] == "u234567890"
    assert db.get_user(dave.id)["status"] == "member"
    assert db.get_link_by_url(CHAT.id, plink.invite_link)["joins"] == 1
    # 审批 + 入群两条消息都发给了管理员
    assert any("入群记录" in m["text"] for m in bot.messages)


def test_chat_member_join_via_username_no_request():
    svc, bot, db = make_svc()
    u = user(123456789, "olduser", "Old")
    ev = run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=None,
                                          via_join_request=True)))
    assert ev["kind"] == "join" and ev["source"] == "public_username"
    event = db.list_recent_events(CHAT.id, 1)[0]
    assert event["score"] == 10 and event["via_join_request"] == 1
    assert any("无来源链接" in m["text"] for m in bot.messages)


def test_chat_member_added_by_admin():
    svc, bot, db = make_svc()
    u = user(123456789, "olduser", "Old")
    ev = run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=None,
                                          via_join_request=None, actor=ADMIN)))
    assert ev["source"] == "added_by_admin"
    event = db.list_recent_events(CHAT.id, 1)[0]
    assert event["score"] == 0


def test_chat_member_leave_and_ban_unban():
    svc, bot, db = make_svc()
    u = user(123456789, "olduser", "Old")
    run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=legacy_link())))
    leave = run(svc.on_chat_member(cm_update(u, m_in(u), m_left(u), ts=NOW + 100)))
    assert leave["kind"] == "leave"
    assert db.count_leaves(CHAT.id, u.id) == 1
    assert db.get_user(u.id)["status"] == "left"

    ban = run(svc.on_chat_member(cm_update(u, m_in(u), m_banned(u), actor=ADMIN, ts=NOW + 200)))
    assert ban["kind"] == "banned"
    assert db.get_user(u.id)["status"] == "banned"

    unban = run(svc.on_chat_member(cm_update(u, m_banned(u), m_left(u), actor=ADMIN, ts=NOW + 300)))
    assert unban["kind"] == "unbanned"

    # 陌生更新（比如禁言状态变化）应被忽略
    nothing = run(svc.on_chat_member(cm_update(
        u, m_restricted(u, True), m_restricted(u, True), ts=NOW + 400)))
    assert nothing is None


def test_chat_member_quarantine_flag_join_detected():
    svc, bot, db = make_svc()
    u = user(123456789, "olduser", "Old")
    ev = run(svc.on_chat_member(cm_update(u, m_left(u), m_restricted(u, True), link=legacy_link())))
    assert ev["kind"] == "join"


# ---------------------------------------------------------------- 专属链接
def test_personal_link_create_reuse_revoke():
    svc, bot, db = make_svc()
    carol = user(234567890, "carol", "Carol")
    r1 = run(svc.get_or_create_personal_link(carol.id))
    assert r1["ok"] and r1["created"] is True
    assert r1["link"] == "https://t.me/+FAKEu234567890"
    call = bot.calls_of("create_chat_invite_link")[0]
    assert call["name"] == "u234567890" and call["creates_join_request"] is True

    r2 = run(svc.get_or_create_personal_link(carol.id))
    assert r2["ok"] and r2["created"] is False and r2["link"] == r1["link"]
    assert len(bot.calls_of("create_chat_invite_link")) == 1

    rev = run(svc.revoke_personal_links(carol.id))
    assert rev["ok"] and rev["revoked"] == 1
    assert bot.calls_of("revoke_chat_invite_link")[0]["invite_link"] == r1["link"]
    assert db.get_active_link_by_owner(CHAT.id, carol.id) is None

    rev2 = run(svc.revoke_personal_links(carol.id))
    assert rev2["ok"] is False

    # 撤销后再次领取会生成新链接
    r3 = run(svc.get_or_create_personal_link(carol.id))
    assert r3["created"] is True and len(bot.calls_of("create_chat_invite_link")) == 2


def test_personal_link_requires_numeric_guard_chat():
    svc, bot, db = make_svc(guard_chat_id=None)
    r = run(svc.get_or_create_personal_link(1))
    assert r["ok"] is False and "GUARD_CHAT_ID" in r["error"]


def test_non_personal_link_named_like_u123_is_still_legacy():
    """别人（非本机器人）创建的 u123 链接不能被当成本机器人的水印。"""
    svc, bot, db = make_svc()
    fake = ChatInviteLink(
        invite_link="https://t.me/+SOMEONEELSE", creator=ADMIN,
        creates_join_request=True, is_primary=False, is_revoked=False, name="u123456789",
    )
    r = run(svc.on_join_request(jr(user(500, "x", "X"), link=fake)))
    assert r["source"] == "legacy_link"


def test_legacy_link_created_by_other_admin_is_masked_and_logged():
    svc, bot, db = make_svc()
    masked = ChatInviteLink(
        invite_link="https://t.me/+…", creator=ADMIN,
        creates_join_request=False, is_primary=False, is_revoked=False, name="promo",
    )
    u = user(8_700_000_001, "x", "X")
    r = run(svc.on_join_request(jr(u, link=masked)))
    row = db.get_join_request(r["request_id"])
    assert row["source"] == "legacy_link" and row["link_url"] == "https://t.me/+…"
    assert "promo" in bot.messages[-1]["text"]


# ---------------------------------------------------------------- 黑名单
def test_blacklist_bans_and_declines_pending():
    svc, bot, db = make_svc()
    bad = user(800001, "bad", "Bad")
    r = run(svc.on_join_request(jr(bad, link=legacy_link())))
    res = run(svc.blacklist(bad.id, "发广告", ADMIN.id))
    assert res["ok"] is True
    assert bot.calls_of("ban_chat_member")[0]["user_id"] == bad.id
    assert db.is_blacklisted(bad.id)
    assert db.get_join_request(r["request_id"])["status"] == "declined"
    assert db.get_user(bad.id)["status"] == "banned"

    res2 = run(svc.unblacklist(bad.id))
    assert res2["ok"] is True
    assert not db.is_blacklisted(bad.id)
    assert bot.calls_of("unban_chat_member")[0]["user_id"] == bad.id


# ---------------------------------------------------------------- 新成员验证
def test_quarantine_join_verify_and_sweep():
    svc, bot, db = make_svc(quarantine_enabled=True, quarantine_minutes=10)
    bot.chat_permissions = ChatPermissions(can_send_messages=True, can_invite_users=False)
    u = user(123456789, "newbie", "Newbie")
    run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=legacy_link())))

    restrict = bot.calls_of("restrict_chat_member")
    assert len(restrict) == 1
    assert restrict[0]["permissions"].can_send_messages is False
    assert restrict[0]["until_date"] == NOW + 50 + 600
    assert db.get_quarantine(CHAT.id, u.id) is not None
    captcha = [m for m in bot.messages if m["chat_id"] == CHAT.id]
    assert captcha and "验证" in captcha[-1]["text"]

    wrong = run(svc.handle_verify(CHAT.id, u.id, clicker_id=ADMIN.id))
    assert wrong["ok"] is False and "本人" in wrong["error"]

    ok = run(svc.handle_verify(CHAT.id, u.id, clicker_id=u.id))
    assert ok["ok"] is True
    unmute = bot.calls_of("restrict_chat_member")[-1]
    assert unmute["permissions"].can_send_messages is True
    assert unmute["permissions"].can_invite_users is False  # 恢复成群的默认权限，而不是全开
    assert db.get_quarantine(CHAT.id, u.id) is None

    again = run(svc.handle_verify(CHAT.id, u.id, clicker_id=u.id))
    assert again["ok"] is False


def test_quarantine_sweep_kicks_expired():
    svc, bot, db = make_svc(quarantine_enabled=True, quarantine_minutes=1)
    db.add_quarantine(CHAT.id, 4242, since=NOW - 200, until=NOW - 10, message_id=7)
    n = run(svc.sweep_quarantines())
    assert n == 1
    ban = bot.calls_of("ban_chat_member")[0]
    assert ban["user_id"] == 4242 and ban["until_date"] == NOW + 60
    assert db.get_quarantine(CHAT.id, 4242) is None
    # 未过期的不会被踢
    db.add_quarantine(CHAT.id, 4243, since=NOW, until=NOW + 600, message_id=8)
    assert run(svc.sweep_quarantines()) == 0


def test_quarantine_restrict_failure_is_swallowed():
    svc, bot, db = make_svc(quarantine_enabled=True)
    bot.fail_methods.add("restrict_chat_member")
    u = user(123456789, "newbie", "Newbie")
    ev = run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=legacy_link())))
    assert ev["kind"] == "join"  # 只是没进 quarantine，入群事件照常记录
    assert db.get_quarantine(CHAT.id, u.id) is None


# ---------------------------------------------------------------- 查询 / 导出
def test_whois_stats_and_export():
    svc, bot, db = make_svc()
    u = user(123456789, "alice", "Alice")
    r = run(svc.on_join_request(jr(u, link=legacy_link())))
    run(svc.decide(r["request_id"], "approve", ADMIN.id))
    run(svc.on_chat_member(cm_update(u, m_in(u), m_in(u), ts=NOW + 60)))  # 无变化 → None
    run(svc.on_chat_member(cm_update(u, m_left(u), m_in(u), link=legacy_link(), ts=NOW + 70)))

    data = svc.whois(u.id)
    assert data["user"]["username"] == "alice"
    assert len(data["requests"]) == 1 and len(data["events"]) == 1
    assert data["blacklisted"] is False

    st = svc.stats(CHAT.id)
    assert st["pending"] == 0 and st["approved"] == 1 and st["joins"] == 1

    raw = svc.db.export_zip()
    assert raw[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        assert "join_requests.csv" in zf.namelist()
