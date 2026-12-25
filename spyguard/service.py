# -*- coding: utf-8 -*-
"""核心业务：入群申请 / 成员变动 / 审批 / 专属链接 / 黑名单 / 验证 quarantine。

只依赖一个「像 telegram.Bot 一样」的对象（方法名同 Bot API），
所以测试和 demo 可以传 FakeBot，不需要真 token。
"""
from __future__ import annotations

import logging
import re
import time

from telegram import ChatPermissions

from . import formatting as F
from .scoring import Applicant, estimate_id_window, score_applicant

logger = logging.getLogger(__name__)

PERSONAL_NAME_RE = re.compile(r"^u(\d+)$")

_MESSAGING_PERMS = dict(
    can_send_messages=True, can_send_audios=True, can_send_documents=True,
    can_send_photos=True, can_send_videos=True, can_send_video_notes=True,
    can_send_voice_notes=True, can_send_polls=True, can_send_other_messages=True,
    can_add_web_page_previews=True, can_react_to_messages=True,
)


def _in_chat(member) -> bool:
    status = getattr(member, "status", None)
    if status in ("creator", "administrator", "member"):
        return True
    if status == "restricted":
        return bool(getattr(member, "is_member", False))
    return False


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class GuardService:
    def __init__(self, bot, db, cfg, now_fn=None):
        self.bot = bot
        self.db = db
        self.cfg = cfg
        self.now = now_fn or time.time

    # ------------------------------------------------------------ 小工具
    def _ts(self) -> int:
        return int(self.now())

    def _timestamp(self, dt) -> int:
        if dt is None:
            return self._ts()
        try:
            return int(dt.timestamp())
        except Exception:
            return self._ts()

    def _chat_allowed(self, chat_id: int) -> bool:
        guard = self.cfg.guard_chat_id
        if guard is None:
            return True
        if isinstance(guard, int):
            return int(chat_id) == guard
        return True  # @username 配置时不按 ID 过滤

    def _owner_user(self, src: dict) -> dict | None:
        owner_id = src.get("link_owner_id")
        return self.db.get_user(owner_id) if owner_id else None

    async def _has_photo(self, user_id: int) -> bool | None:
        try:
            photos = await self.bot.get_user_profile_photos(user_id=user_id, limit=1)
            return int(getattr(photos, "total_count", 0) or 0) > 0
        except Exception:
            logger.debug("获取头像失败 user=%s", user_id, exc_info=True)
            return None

    async def _send(self, chat_id, text, reply_markup=None) -> int:
        try:
            msg = await self.bot.send_message(chat_id=chat_id, text=text,
                                              reply_markup=reply_markup)
            return int(getattr(msg, "message_id", 0) or 0)
        except Exception:
            logger.warning("发送消息失败 chat=%s", chat_id, exc_info=True)
            return 0

    # ------------------------------------------------------------ 来源解析
    def _resolve_source(self, chat_id: int, link) -> dict:
        """把 ChatInviteLink 解析成来源。

        只有本机器人创建的、登记在 invite_links 里的 u<id> 链接才算「个人专属链接」；
        其余（旧公共链接、其他管理员创建的链接、链接名为空）一律算 legacy_link。
        注意：别人创建的链接，invite_link 后半段会被 Telegram 打码成 «…»。
        """
        info = {
            "source": "public_username", "link_name": None, "link_url": None,
            "link_creator_id": None, "link_owner_id": None, "row": None,
        }
        if link is None:
            return info
        link_url = getattr(link, "invite_link", None)
        name = getattr(link, "name", None)
        creator = getattr(link, "creator", None)
        creator_id = getattr(creator, "id", None) if creator is not None else None
        info.update(link_name=name, link_url=link_url, link_creator_id=creator_id)

        row = self.db.get_link_by_url(chat_id, link_url) if link_url else None
        owner_id = row.get("owner_user_id") if row else None
        if owner_id is None and name:
            m = PERSONAL_NAME_RE.match(str(name).strip())
            if m:
                candidate = int(m.group(1))
                known = self.db.get_active_link_by_owner(chat_id, candidate)
                if known is not None and known.get("name") == name:
                    owner_id = candidate
                    row = known
        if owner_id is not None:
            info["source"] = "personal_link"
            info["link_owner_id"] = owner_id
            info["row"] = row
        else:
            info["source"] = "legacy_link"
        return info

    def _build_applicant(self, chat_id: int, user, *, bio, has_photo, src: dict):
        a = Applicant(
            user_id=user.id,
            username=getattr(user, "username", None),
            first_name=getattr(user, "first_name", "") or "",
            last_name=getattr(user, "last_name", None),
            language_code=getattr(user, "language_code", None),
            is_premium=bool(getattr(user, "is_premium", False)),
            is_bot=bool(getattr(user, "is_bot", False)),
            bio=bio,
            has_photo=has_photo,
            source=src["source"],
            link_name=src.get("link_name"),
            link_url=src.get("link_url"),
            link_creator_id=src.get("link_creator_id"),
            link_owner_id=src.get("link_owner_id"),
            prior_declines=self.db.count_prior_declines(chat_id, user.id),
            prior_leaves=self.db.count_leaves(chat_id, user.id),
            blacklisted=self.db.is_blacklisted(user.id),
            bio_matches_banned=self.db.bio_matches_banned(bio),
        )
        return a, score_applicant(a)

    # ------------------------------------------------------------ 入群申请
    async def on_join_request(self, jr) -> dict | None:
        chat_id = int(jr.chat.id)
        if not self._chat_allowed(chat_id):
            return None
        user = jr.from_user
        ts = self._timestamp(jr.date)
        bio = getattr(jr, "bio", None)
        src = self._resolve_source(chat_id, getattr(jr, "invite_link", None))
        photo = await self._has_photo(user.id)
        applicant, res = self._build_applicant(
            chat_id, user, bio=bio, has_photo=photo, src=src
        )
        window, _ = estimate_id_window(user.id)
        self.db.upsert_user(
            user_id=user.id, ts=ts, username=user.username,
            first_name=user.first_name or "", last_name=user.last_name,
            language_code=user.language_code, is_premium=bool(user.is_premium),
            is_bot=bool(user.is_bot), bio=bio, has_photo=photo,
            id_window=window, status="applicant",
            score=res.score, reasons=res.reasons_json(),
        )
        rid = self.db.create_join_request(
            chat_id=chat_id, user_id=user.id, date=ts, bio=bio,
            source=src["source"], link_name=src.get("link_name"),
            link_url=src.get("link_url"), link_creator_id=src.get("link_creator_id"),
            link_owner_id=src.get("link_owner_id"),
            score=res.score, reasons=res.reasons_json(),
        )
        self.db.bump_link_stats(
            chat_id, link=src.get("link_url"), owner_user_id=src.get("link_owner_id"),
            join_requests=1, suspicious=1 if res.score >= 60 else 0,
        )

        auto_declined = False
        if user.is_bot or applicant.blacklisted or res.score >= self.cfg.auto_decline_score:
            try:
                await self.bot.decline_chat_join_request(chat_id=chat_id, user_id=user.id)
                self.db.update_join_request(
                    rid, status="auto_declined", decided_by=0, decided_at=ts
                )
                auto_declined = True
            except Exception:
                logger.warning("自动拒绝失败 user=%s", user.id, exc_info=True)

        if self.cfg.admin_chat_id is not None:
            req = self.db.get_join_request(rid)
            user_row = self.db.get_user(user.id)
            text = F.pending_card(req, user_row, self._owner_user(src), self.cfg.tz_offset)
            markup = None
            if auto_declined:
                text += (
                    f"\n⛔ 已自动拒绝（机器人 / 黑名单 / 可疑度≥{self.cfg.auto_decline_score}）"
                )
            else:
                markup = F.pending_keyboard(rid, user.id)
            mid = await self._send(self.cfg.admin_chat_id, text, markup)
            if mid:
                self.db.update_join_request(rid, notify_message_id=mid)

        return {
            "request_id": rid, "score": res.score, "level": res.level,
            "auto_declined": auto_declined, "source": src["source"],
        }

    # ------------------------------------------------------------ 成员变动
    async def on_chat_member(self, cm) -> dict | None:
        chat_id = int(cm.chat.id)
        if not self._chat_allowed(chat_id):
            return None
        old_m, new_m = cm.old_chat_member, cm.new_chat_member
        old_in, new_in = _in_chat(old_m), _in_chat(new_m)
        old_status = getattr(old_m, "status", None)
        new_status = getattr(new_m, "status", None)
        user = new_m.user
        ts = self._timestamp(cm.date)

        if not old_in and new_in:
            kind = "join"
        elif old_in and not new_in:
            kind = "banned" if new_status == "kicked" else "leave"
        elif old_status == "kicked" and new_status == "left":
            kind = "unbanned"
        elif old_status == "left" and new_status == "kicked":
            kind = "banned"
        else:
            return None

        actor = getattr(cm, "from_user", None)
        actor_id = getattr(actor, "id", 0) or 0

        if kind == "join":
            pending = self.db.reconcile_pending_request(chat_id, user.id, ts)
            link = getattr(cm, "invite_link", None)
            via_join_request = bool(getattr(cm, "via_join_request", None))
            if link is not None:
                src = self._resolve_source(chat_id, link)
            else:
                src = {
                    "source": "public_username", "link_name": None, "link_url": None,
                    "link_creator_id": None, "link_owner_id": None, "row": None,
                }
                if not via_join_request and actor is not None and actor.id != user.id:
                    src["source"] = "added_by_admin"
            # 若审批走的是带链接的申请，但 chat_member 事件里没带链接，用申请记录补全归属
            if pending is not None and src["source"] in ("public_username", "unknown"):
                src = {
                    "source": pending["source"], "link_name": pending.get("link_name"),
                    "link_url": pending.get("link_url"),
                    "link_creator_id": pending.get("link_creator_id"),
                    "link_owner_id": pending.get("link_owner_id"), "row": None,
                }

            if pending is not None:
                score, reasons = pending["score"], pending["reasons"]
                bio = pending.get("bio")
            else:
                existing = self.db.get_user(user.id) or {}
                _, res = self._build_applicant(
                    chat_id, user, bio=existing.get("bio"),
                    has_photo=existing.get("has_photo"), src=src,
                )
                score, reasons, bio = res.score, res.reasons_json(), existing.get("bio")

            window, _ = estimate_id_window(user.id)
            self.db.upsert_user(
                user_id=user.id, ts=ts, username=user.username,
                first_name=user.first_name or "", last_name=user.last_name,
                language_code=user.language_code, is_premium=bool(user.is_premium),
                is_bot=bool(user.is_bot), bio=bio, has_photo=None,
                id_window=window, status="member", score=score, reasons=reasons,
            )
            ev_id = self.db.add_event(
                chat_id=chat_id, user_id=user.id, date=ts, kind="join",
                source=src["source"], link_name=src.get("link_name"),
                link_url=src.get("link_url"), link_creator_id=src.get("link_creator_id"),
                link_owner_id=src.get("link_owner_id"), via_join_request=via_join_request,
                actor_id=actor_id, score=score or 0, reasons=reasons or [],
            )
            self.db.bump_link_stats(
                chat_id, link=src.get("link_url"), owner_user_id=src.get("link_owner_id"),
                joins=1,
                suspicious=1 if (pending is None and (score or 0) >= 60) else 0,
            )
            target = (
                self.cfg.log_chat_id if self.cfg.log_chat_id is not None
                else self.cfg.admin_chat_id
            )
            if target is not None:
                ev = self.db._one("SELECT * FROM events WHERE id=?", (ev_id,)) or {}
                user_row = self.db.get_user(user.id)
                text = F.join_card(ev, user_row, self._owner_user(src), self.cfg.tz_offset)
                await self._send(target, text)
            if (
                self.cfg.quarantine_enabled and not user.is_bot
                and new_status in ("member", "restricted")
            ):
                await self._start_quarantine(chat_id, user, ts)
            return {
                "kind": "join", "event_id": ev_id, "score": score,
                "source": src["source"], "pending_reconciled": pending is not None,
            }

        status_map = {"leave": "left", "banned": "banned", "unbanned": "left"}
        self.db.set_user_status(user.id, status_map.get(kind, "unknown"))
        ev_id = self.db.add_event(
            chat_id=chat_id, user_id=user.id, date=ts, kind=kind,
            source=None, link_name=None, link_url=None, link_creator_id=None,
            link_owner_id=None, via_join_request=False, actor_id=actor_id,
            score=0, reasons=[],
        )
        return {"kind": kind, "event_id": ev_id}

    # ------------------------------------------------------------ 审批
    async def decide(self, request_id: int, action: str, admin_id: int) -> dict:
        row = self.db.get_join_request(request_id)
        if row is None:
            return {"ok": False, "error": "找不到该申请"}
        if row["status"] != "pending":
            return {
                "ok": False,
                "error": f"该申请已处理（{F.STATUS_LABEL.get(row['status'], row['status'])}）",
                "row": row,
            }
        ts = self._ts()
        try:
            if action == "approve":
                await self.bot.approve_chat_join_request(
                    chat_id=row["chat_id"], user_id=row["user_id"]
                )
                status = "approved"
            else:
                await self.bot.decline_chat_join_request(
                    chat_id=row["chat_id"], user_id=row["user_id"]
                )
                status = "declined"
            self.db.update_join_request(
                request_id, status=status, decided_by=admin_id, decided_at=ts
            )
            return {"ok": True, "action": action, "row": self.db.get_join_request(request_id)}
        except Exception as e:
            # 常见原因：管理员已经在 Telegram 客户端点过同意/拒绝了
            self.db.update_join_request(
                request_id, status="handled_outside", decided_by=admin_id, decided_at=ts
            )
            return {
                "ok": False,
                "error": f"Telegram 返回错误（可能已在客户端处理）：{e}",
                "row": self.db.get_join_request(request_id),
            }

    async def decide_by_user(self, chat_id: int, user_id: int, action: str,
                             admin_id: int) -> dict:
        pending = self.db.latest_pending_request(chat_id, user_id)
        if pending is None:
            return {"ok": False, "error": f"该用户没有待处理的入群申请（ID {user_id}）"}
        return await self.decide(pending["id"], action, admin_id)

    # ------------------------------------------------------------ 个人专属链接
    async def get_or_create_personal_link(self, user_id: int,
                                          chat_id: int | None = None) -> dict:
        guard = chat_id if chat_id is not None else self.cfg.guard_chat_id
        gid = _as_int(guard)
        if gid is None:
            return {"ok": False, "error": "未配置数字 GUARD_CHAT_ID（在群里发 /id 可查看）"}
        existing = self.db.get_active_link_by_owner(gid, user_id)
        if existing is not None:
            return {
                "ok": True, "created": False, "link": existing["link"],
                "name": existing["name"], "row": existing,
            }
        name = f"u{user_id}"
        try:
            link_obj = await self.bot.create_chat_invite_link(
                chat_id=gid, name=name,
                creates_join_request=bool(self.cfg.personal_link_require_approval),
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}
        creator = getattr(link_obj, "creator", None)
        row = self.db.add_invite_link(
            chat_id=gid, link=link_obj.invite_link,
            name=getattr(link_obj, "name", None) or name,
            owner_user_id=user_id,
            creator_id=getattr(creator, "id", None),
            creates_join_request=bool(getattr(
                link_obj, "creates_join_request", self.cfg.personal_link_require_approval
            )),
            created_at=self._ts(),
            is_primary=bool(getattr(link_obj, "is_primary", False)),
        )
        return {
            "ok": True, "created": True, "link": link_obj.invite_link,
            "name": name, "row": row,
        }

    async def revoke_personal_links(self, user_id: int,
                                    chat_id: int | None = None) -> dict:
        guard = chat_id if chat_id is not None else self.cfg.guard_chat_id
        gid = _as_int(guard)
        if gid is None:
            return {"ok": False, "error": "未配置数字 GUARD_CHAT_ID"}
        rows = [
            r for r in self.db.list_invite_links(gid)
            if r.get("owner_user_id") == user_id and not r.get("revoked_at")
        ]
        if not rows:
            return {"ok": False, "error": "该用户没有有效的专属链接"}
        ts = self._ts()
        revoked, errors = 0, []
        for r in rows:
            try:
                await self.bot.revoke_chat_invite_link(chat_id=gid, invite_link=r["link"])
                self.db.mark_link_revoked(gid, r["link"], ts)
                revoked += 1
            except Exception as e:
                errors.append(str(e))
        return {"ok": revoked > 0, "revoked": revoked, "errors": errors}

    # ------------------------------------------------------------ 黑名单
    async def blacklist(self, user_id: int, reason: str, admin_id: int) -> dict:
        ts = self._ts()
        self.db.add_blacklist(user_id, reason, ts, admin_id)
        errors = []
        guard = self.cfg.guard_chat_id
        if guard is not None:
            try:
                await self.bot.ban_chat_member(
                    chat_id=guard, user_id=user_id, revoke_messages=True
                )
            except Exception as e:
                errors.append(str(e))
            gid = _as_int(guard)
            pending = self.db.latest_pending_request(gid, user_id) if gid is not None else None
            if pending is not None:
                try:
                    await self.bot.decline_chat_join_request(chat_id=guard, user_id=user_id)
                    self.db.update_join_request(
                        pending["id"], status="declined", decided_by=admin_id, decided_at=ts
                    )
                except Exception:
                    pass
        self.db.set_user_status(user_id, "banned")
        return {"ok": not errors, "errors": errors}

    async def unblacklist(self, user_id: int) -> dict:
        self.db.remove_blacklist(user_id)
        errors = []
        if self.cfg.guard_chat_id is not None:
            try:
                await self.bot.unban_chat_member(
                    chat_id=self.cfg.guard_chat_id, user_id=user_id, only_if_banned=True
                )
            except Exception as e:
                errors.append(str(e))
        return {"ok": not errors, "errors": errors}

    # ------------------------------------------------------------ 新成员验证（可选）
    async def _member_permissions(self, chat_id: int) -> ChatPermissions:
        try:
            chat = await self.bot.get_chat(chat_id)
            perms = getattr(chat, "permissions", None)
            if perms is not None:
                return perms
        except Exception:
            pass
        return ChatPermissions(**_MESSAGING_PERMS)

    async def _start_quarantine(self, chat_id: int, user, ts: int) -> None:
        until = ts + max(1, int(self.cfg.quarantine_minutes)) * 60
        try:
            await self.bot.restrict_chat_member(
                chat_id=chat_id, user_id=user.id,
                permissions=ChatPermissions(can_send_messages=False),
                until_date=until, use_independent_chat_permissions=True,
            )
        except Exception:
            logger.warning("禁言新成员失败 user=%s", user.id, exc_info=True)
            return
        name = user.first_name or f"用户{user.id}"
        mid = await self._send(
            chat_id, F.captcha_text(name, self.cfg.quarantine_minutes),
            F.verify_keyboard(user.id),
        )
        self.db.add_quarantine(chat_id, user.id, ts, until, mid)

    async def handle_verify(self, chat_id: int, user_id: int, clicker_id: int) -> dict:
        q = self.db.get_quarantine(chat_id, user_id)
        if q is None:
            return {"ok": False, "error": "没有待验证记录（可能已验证或已过期）"}
        if int(clicker_id) != int(user_id):
            return {"ok": False, "error": "只有申请人本人可以点击验证"}
        perms = await self._member_permissions(chat_id)
        try:
            await self.bot.restrict_chat_member(
                chat_id=chat_id, user_id=user_id, permissions=perms,
                use_independent_chat_permissions=True,
            )
        except Exception as e:
            logger.warning("解除禁言失败 user=%s", user_id, exc_info=True)
            return {"ok": False, "error": f"解除禁言失败：{e}"}
        self.db.remove_quarantine(chat_id, user_id)
        if q.get("message_id"):
            try:
                await self.bot.edit_message_text(
                    chat_id=chat_id, message_id=q["message_id"],
                    text="✅ 验证通过，可以正常发言了。", reply_markup=None,
                )
            except Exception:
                pass
        return {"ok": True}

    async def sweep_quarantines(self) -> int:
        now = self._ts()
        rows = self.db.list_expired_quarantines(now)
        for q in rows:
            try:
                # 60 秒的短封禁 = 移出群聊（>30s 才不会被当成永久封禁）
                await self.bot.ban_chat_member(
                    chat_id=q["chat_id"], user_id=q["user_id"], until_date=now + 60
                )
            except Exception:
                logger.warning("移出未验证成员失败 user=%s", q["user_id"], exc_info=True)
            self.db.remove_quarantine(q["chat_id"], q["user_id"])
            if q.get("message_id"):
                try:
                    await self.bot.edit_message_text(
                        chat_id=q["chat_id"], message_id=q["message_id"],
                        text="⌛ 超时未验证，已移出本群。", reply_markup=None,
                    )
                except Exception:
                    pass
        return len(rows)

    # ------------------------------------------------------------ 查询
    def whois(self, user_id: int) -> dict:
        user = self.db.get_user(user_id) or {"user_id": user_id, "status": "unknown"}
        return {
            "user": user,
            "user_id": user_id,
            "blacklisted": self.db.is_blacklisted(user_id),
            "requests": self.db.list_user_requests(user_id, limit=10),
            "events": self.db.list_user_events(user_id, limit=10),
            "links": [
                l for l in self.db.list_invite_links()
                if l.get("owner_user_id") == user_id
            ],
        }

    def stats(self, chat_id: int | None = None) -> dict:
        return self.db.stats(chat_id)

    def pending(self, chat_id: int | None = None, limit: int = 10) -> list[dict]:
        return self.db.list_pending(chat_id, limit)

    def recent_events(self, chat_id: int | None = None, limit: int = 10) -> list[dict]:
        return self.db.list_recent_events(chat_id, limit)

    def invite_links(self, chat_id: int | None = None) -> list[dict]:
        return [l for l in self.db.list_invite_links(chat_id) if l.get("owner_user_id")]
