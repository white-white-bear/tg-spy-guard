# -*- coding: utf-8 -*-
"""离线演示：不连 Telegram，用 FakeBot + 内存数据库跑一遍完整流程。

运行：python -m spyguard.demo
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from telegram import (
    Chat,
    ChatInviteLink,
    ChatJoinRequest,
    ChatMemberLeft,
    ChatMemberMember,
    ChatMemberUpdated,
    User,
)

from .config import Config
from .db import Database
from .fakebot import FakeBot
from . import formatting as F
from .service import GuardService

CHAT = Chat(id=-1001234567890, type="supergroup", title="测试群", username="testgroup")
ADMIN = User(id=1, first_name="群主", is_bot=False, username="owner")
BOT_ID = 999


def _user(uid, username=None, first=None, is_bot=False):
    return User(id=uid, first_name=first or f"用户{uid}", is_bot=is_bot, username=username)


def _legacy_link(name="old-public"):
    return ChatInviteLink(
        invite_link="https://t.me/+OLDpublicLink",
        creator=ADMIN,
        creates_join_request=False,
        is_primary=True,
        is_revoked=False,
        name=name,
    )


def _jr(user, *, bio=None, link=None, ts=1_798_000_000):
    return ChatJoinRequest(
        chat=CHAT, from_user=user,
        date=datetime.fromtimestamp(ts, tz=timezone.utc),
        user_chat_id=user.id, bio=bio, invite_link=link,
    )


def _join_event(user, *, link=None, old=None, ts=1_798_000_100):
    return ChatMemberUpdated(
        chat=CHAT, from_user=user,
        date=datetime.fromtimestamp(ts, tz=timezone.utc),
        old_chat_member=old or ChatMemberLeft(user=user),
        new_chat_member=ChatMemberMember(user=user),
        invite_link=link,
    )


def _print_msg(prefix, msg):
    print(f"\n--- {prefix}（chat {msg['chat_id']}）---")
    print(msg["text"])


async def run():
    cfg = Config(
        bot_token="demo",
        guard_chat_id=CHAT.id,
        admin_chat_id=ADMIN.id,
        db_path=":memory:",
        auto_decline_score=80,
        quarantine_enabled=False,
    )
    bot = FakeBot(has_photo=True, bot_id=BOT_ID)
    db = Database(":memory:")
    svc = GuardService(bot, db, cfg)

    print("=" * 70)
    print("tg-spy-guard 离线演示：断旧 → 设闸 → 水印 → 画像")
    print("=" * 70)

    # 1. 老群员 A：通过旧的公开链接申请进来，资料正常
    alice = _user(123456789, "alice", "Alice")
    bot.has_photo = True
    r = await svc.on_join_request(_jr(alice, link=_legacy_link(), ts=1_798_000_000))
    print(f"\n[1] 老群员 Alice 通过旧公共链接申请 → 可疑度 {r['score']}（{r['level']}），来源 {r['source']}")
    _print_msg("推送给 ADMIN_CHAT_ID 的审批卡片", bot.messages[-1])
    res = await svc.decide(r["request_id"], "approve", ADMIN.id)
    print("管理员点批准 →", "成功" if res["ok"] else res["error"])
    ev = await svc.on_chat_member(_join_event(alice, link=_legacy_link(), ts=1_798_000_100))
    print("入群事件已记录：", ev)

    # 2. 骗子 B：新 ID + 无用户名 + 无头像 + 引流简介 + 旧公共链接
    scammer = _user(8712345678, None, "福利专员")
    bot.has_photo = False
    r = await svc.on_join_request(_jr(
        scammer, bio="加群领福利 t.me/spam_channel", link=_legacy_link(), ts=1_798_000_200
    ))
    print(f"\n[2] 骗子 B 通过旧公共链接申请 → 可疑度 {r['score']}（{r['level']}）")
    _print_msg("审批卡片", bot.messages[-1])
    res = await svc.decide(r["request_id"], "decline", ADMIN.id)
    print("管理员点拒绝 →", "成功" if res["ok"] else res["error"])

    # 3. 群员 Carol 领取个人专属链接（水印）
    carol = _user(234567890, "carol", "Carol")
    db.upsert_user(user_id=carol.id, ts=1_798_000_250, username="carol", first_name="Carol",
                   has_photo=True, status="member")
    link = await svc.get_or_create_personal_link(carol.id)
    print(f"\n[3] Carol 私聊机器人 /mylink → 专属链接：{link['link']}（name={link['name']}）")
    carol_link = ChatInviteLink(
        invite_link=link["link"],
        creator=User(id=BOT_ID, first_name="GuardBot", is_bot=True),
        creates_join_request=True, is_primary=False, is_revoked=False, name=link["name"],
    )

    # 4. Carol 的朋友 D 通过她的专属链接申请 → 归属到 Carol
    dave = _user(8700000001, "dave_friend", "Dave")
    bot.has_photo = True
    r = await svc.on_join_request(_jr(dave, link=carol_link, ts=1_798_000_300))
    print(f"\n[4] Dave 通过 Carol 的专属链接申请 → 可疑度 {r['score']}（{r['level']}），来源 {r['source']}")
    _print_msg("审批卡片（来源显示持有人）", bot.messages[-1])
    await svc.decide(r["request_id"], "approve", ADMIN.id)
    await svc.on_chat_member(_join_event(dave, link=carol_link, ts=1_798_000_400))

    # 5. 骗子 E 也用了 Carol 的链接 → 链接被泄露，可定位到 Carol
    scam_e = _user(8800000000, None, "推广")
    bot.has_photo = False
    r = await svc.on_join_request(_jr(
        scam_e, bio="兼职日结 加 t.me/earn", link=carol_link, ts=1_798_000_500
    ))
    print(f"\n[5] 骗子 E 通过 Carol 的专属链接申请 → 可疑度 {r['score']}（{r['level']}）")
    _print_msg("审批卡片：来源 = 个人专属链接 → 持有人 @carol", bot.messages[-1])
    await svc.decide(r["request_id"], "decline", ADMIN.id)
    print("→ 结论：E 用的是 Carol 的专属链接 → 定位到持有人 Carol；可 /revoke 234567890 撤销并排查她的链接")

    # 6. whois / links / stats
    print("\n" + "=" * 70)
    print("whois(Dave)：")
    print(F.whois_card(svc.whois(dave.id), cfg.tz_offset))
    print("\nlinks：")
    for lk in svc.invite_links():
        print(f"  {lk['name']} owner={lk['owner_user_id']} 申请={lk['join_requests']} "
              f"入群={lk['joins']} 可疑={lk['suspicious']}")
    print("\nstats：")
    print(F.stats_text(svc.stats(CHAT.id)))
    print("\n离线演示结束。真实部署见 README / docs/操作清单.md。")


if __name__ == "__main__":
    asyncio.run(run())
