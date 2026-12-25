# -*- coding: utf-8 -*-
"""离线 FakeBot：不连 Telegram，用来跑 demo 和单元测试。"""
from __future__ import annotations

from types import SimpleNamespace

from telegram import ChatInviteLink, User, UserProfilePhotos


class FakeBot:
    def __init__(self, has_photo: bool = True, bot_id: int = 999):
        self.has_photo = has_photo
        self.bot_id = bot_id
        self.calls: list[tuple[str, dict]] = []
        self.messages: list[dict] = []
        self.edits: list[dict] = []
        self.documents: list[dict] = []
        self.member_statuses: dict[tuple, str] = {}
        self.chat_permissions = None
        self.fail_methods: set[str] = set()
        self._mid = 1000

    def _record(self, method: str, **kw) -> dict:
        if method in self.fail_methods:
            raise RuntimeError(f"fake failure: {method}")
        self.calls.append((method, kw))
        return kw

    def call_names(self) -> list[str]:
        return [name for name, _ in self.calls]

    def calls_of(self, name: str) -> list[dict]:
        return [kw for n, kw in self.calls if n == name]

    async def get_user_profile_photos(self, user_id: int, limit: int = 1, **kw):
        self._record("get_user_profile_photos", user_id=user_id, limit=limit)
        return UserProfilePhotos(total_count=1 if self.has_photo else 0, photos=[])

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self._record("send_message", chat_id=chat_id, text=text, reply_markup=reply_markup)
        self._mid += 1
        self.messages.append({
            "chat_id": chat_id, "text": text, "reply_markup": reply_markup,
            "message_id": self._mid,
        })
        return SimpleNamespace(message_id=self._mid, chat_id=chat_id)

    async def edit_message_text(self, chat_id=None, message_id=None, text=None,
                                reply_markup=None, **kw):
        self._record("edit_message_text", chat_id=chat_id, message_id=message_id,
                     text=text, reply_markup=reply_markup)
        self.edits.append({"chat_id": chat_id, "message_id": message_id, "text": text})
        return True

    async def approve_chat_join_request(self, chat_id, user_id, **kw):
        self._record("approve_chat_join_request", chat_id=chat_id, user_id=user_id)
        return True

    async def decline_chat_join_request(self, chat_id, user_id, **kw):
        self._record("decline_chat_join_request", chat_id=chat_id, user_id=user_id)
        return True

    async def create_chat_invite_link(self, chat_id, name=None, creates_join_request=True,
                                      expire_date=None, member_limit=None, **kw):
        self._record("create_chat_invite_link", chat_id=chat_id, name=name,
                     creates_join_request=creates_join_request)
        return ChatInviteLink(
            invite_link=f"https://t.me/+FAKE{name}",
            creator=User(id=self.bot_id, first_name="GuardBot", is_bot=True),
            creates_join_request=bool(creates_join_request),
            is_primary=False, is_revoked=False, name=name,
        )

    async def revoke_chat_invite_link(self, chat_id, invite_link, **kw):
        self._record("revoke_chat_invite_link", chat_id=chat_id, invite_link=invite_link)
        return True

    async def ban_chat_member(self, chat_id, user_id, until_date=None,
                              revoke_messages=False, **kw):
        self._record("ban_chat_member", chat_id=chat_id, user_id=user_id,
                     until_date=until_date)
        return True

    async def unban_chat_member(self, chat_id, user_id, only_if_banned=True, **kw):
        self._record("unban_chat_member", chat_id=chat_id, user_id=user_id)
        return True

    async def restrict_chat_member(self, chat_id, user_id, permissions, until_date=None,
                                   use_independent_chat_permissions=True, **kw):
        self._record("restrict_chat_member", chat_id=chat_id, user_id=user_id,
                     permissions=permissions, until_date=until_date,
                     use_independent_chat_permissions=use_independent_chat_permissions)
        return True

    async def get_chat(self, chat_id, **kw):
        self._record("get_chat", chat_id=chat_id)
        return SimpleNamespace(id=chat_id, permissions=self.chat_permissions, title="测试群")

    async def get_chat_member(self, chat_id, user_id, **kw):
        self._record("get_chat_member", chat_id=chat_id, user_id=user_id)
        status = self.member_statuses.get((chat_id, user_id), "member")
        return SimpleNamespace(
            status=status,
            is_member=status in ("member", "administrator", "creator", "restricted"),
        )

    async def get_me(self, **kw):
        return SimpleNamespace(id=self.bot_id, username="fake_guard_bot")

    async def send_document(self, chat_id, document, filename=None, caption=None, **kw):
        self._record("send_document", chat_id=chat_id, filename=filename, caption=caption)
        self.documents.append({"chat_id": chat_id, "filename": filename, "size": len(document)})
        return SimpleNamespace(message_id=self._mid)
