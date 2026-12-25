# -*- coding: utf-8 -*-
"""SQLite 存储层。所有方法同步、短事务；单进程事件循环里够用。"""
from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
import zipfile

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    first_name     TEXT,
    last_name      TEXT,
    language_code  TEXT,
    is_premium     INTEGER NOT NULL DEFAULT 0,
    is_bot         INTEGER NOT NULL DEFAULT 0,
    bio            TEXT,
    has_photo      INTEGER,
    id_window      TEXT,
    first_seen     INTEGER NOT NULL DEFAULT 0,
    last_seen      INTEGER NOT NULL DEFAULT 0,
    score          INTEGER NOT NULL DEFAULT 0,
    reasons        TEXT NOT NULL DEFAULT '[]',
    status         TEXT NOT NULL DEFAULT 'unknown'
);
CREATE TABLE IF NOT EXISTS join_requests (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id           INTEGER NOT NULL,
    user_id           INTEGER NOT NULL,
    date              INTEGER NOT NULL,
    bio               TEXT,
    source            TEXT NOT NULL DEFAULT 'unknown',
    link_name         TEXT,
    link_url          TEXT,
    link_creator_id   INTEGER,
    link_owner_id     INTEGER,
    score             INTEGER NOT NULL DEFAULT 0,
    reasons           TEXT NOT NULL DEFAULT '[]',
    status            TEXT NOT NULL DEFAULT 'pending',
    decided_by        INTEGER NOT NULL DEFAULT 0,
    decided_at        INTEGER NOT NULL DEFAULT 0,
    notify_message_id INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_jr_pending ON join_requests(chat_id, user_id, status);
CREATE TABLE IF NOT EXISTS events (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id          INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    date             INTEGER NOT NULL,
    kind             TEXT NOT NULL,
    source           TEXT,
    link_name        TEXT,
    link_url         TEXT,
    link_creator_id  INTEGER,
    link_owner_id    INTEGER,
    via_join_request INTEGER NOT NULL DEFAULT 0,
    actor_id         INTEGER NOT NULL DEFAULT 0,
    score            INTEGER NOT NULL DEFAULT 0,
    reasons          TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_events_user ON events(chat_id, user_id, kind);
CREATE TABLE IF NOT EXISTS invite_links (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id              INTEGER NOT NULL,
    link                 TEXT NOT NULL,
    name                 TEXT,
    owner_user_id        INTEGER,
    creator_id           INTEGER,
    creates_join_request INTEGER NOT NULL DEFAULT 1,
    is_primary           INTEGER NOT NULL DEFAULT 0,
    created_at           INTEGER NOT NULL DEFAULT 0,
    revoked_at           INTEGER NOT NULL DEFAULT 0,
    join_requests        INTEGER NOT NULL DEFAULT 0,
    joins                INTEGER NOT NULL DEFAULT 0,
    suspicious           INTEGER NOT NULL DEFAULT 0,
    UNIQUE(chat_id, link)
);
CREATE TABLE IF NOT EXISTS blacklist (
    user_id  INTEGER PRIMARY KEY,
    reason   TEXT,
    added_at INTEGER NOT NULL DEFAULT 0,
    added_by INTEGER
);
CREATE TABLE IF NOT EXISTS quarantines (
    chat_id    INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    since      INTEGER NOT NULL,
    until      INTEGER NOT NULL,
    message_id INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, user_id)
);
"""

_JSON_COLS = {"reasons"}


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    for col in _JSON_COLS:
        if col in d and isinstance(d[col], str):
            try:
                d[col] = json.loads(d[col])
            except (ValueError, TypeError):
                d[col] = []
    if "has_photo" in d and d["has_photo"] is not None:
        d["has_photo"] = bool(d["has_photo"])
    return d


class Database:
    def __init__(self, path: str = ":memory:"):
        self.path = path
        if path != ":memory:":
            parent = os.path.dirname(os.path.abspath(path))
            if parent:
                os.makedirs(parent, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    # ------------------------------------------------------------ 基础
    def _exec(self, sql: str, params=()) -> sqlite3.Cursor:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def _all(self, sql: str, params=()) -> list[dict]:
        return [_row_to_dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def _one(self, sql: str, params=()) -> dict | None:
        return _row_to_dict(self.conn.execute(sql, params).fetchone())

    # ------------------------------------------------------------ users
    def get_user(self, user_id: int) -> dict | None:
        return self._one("SELECT * FROM users WHERE user_id=?", (user_id,))

    def infer_user(self, user_id: int) -> dict:
        """群管理员直接 /approve 一个从未见过的 ID 时补一条最小记录。"""
        user = self.get_user(user_id)
        if user is None:
            self._exec(
                "INSERT INTO users (user_id, first_name, status) VALUES (?,?,?)",
                (user_id, "", "unknown"),
            )
            user = self.get_user(user_id)
        return user

    def set_user_status(self, user_id: int, status: str) -> None:
        user = self.get_user(user_id)
        if user is None:
            self._exec(
                "INSERT INTO users (user_id, first_name, status) VALUES (?,?,?)",
                (user_id, "", status),
            )
        else:
            self._exec("UPDATE users SET status=? WHERE user_id=?", (status, user_id))

    def upsert_user(
        self,
        *,
        user_id: int,
        ts: int,
        username: str | None = None,
        first_name: str = "",
        last_name: str | None = None,
        language_code: str | None = None,
        is_premium: bool = False,
        is_bot: bool = False,
        bio: str | None = None,
        has_photo: bool | None = None,
        id_window: str | None = None,
        status: str | None = None,
        score: int | None = None,
        reasons: list | None = None,
    ) -> dict:
        existing = self.get_user(user_id)
        reasons_s = json.dumps(reasons, ensure_ascii=False) if reasons is not None else None
        if existing is None:
            self._exec(
                """INSERT INTO users
                   (user_id, username, first_name, last_name, language_code,
                    is_premium, is_bot, bio, has_photo, id_window,
                    first_seen, last_seen, score, reasons, status)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    user_id, username, first_name, last_name, language_code,
                    int(bool(is_premium)), int(bool(is_bot)), bio,
                    None if has_photo is None else int(bool(has_photo)), id_window,
                    ts, ts, score or 0, reasons_s or "[]", status or "unknown",
                ),
            )
        else:
            sets = [
                "last_seen=?", "username=?", "first_name=?", "last_name=?",
                "language_code=?", "is_premium=?", "is_bot=?",
            ]
            params: list = [
                ts, username, first_name, last_name, language_code,
                int(bool(is_premium)), int(bool(is_bot)),
            ]
            optional = {
                "bio": bio,
                "has_photo": None if has_photo is None else int(bool(has_photo)),
                "id_window": id_window,
                "status": status,
                "score": score,
                "reasons": reasons_s,
            }
            for col, val in optional.items():
                if val is not None:
                    sets.append(f"{col}=?")
                    params.append(val)
            params.append(user_id)
            self._exec(f"UPDATE users SET {', '.join(sets)} WHERE user_id=?", params)
        return self.get_user(user_id)

    # ------------------------------------------------------------ join_requests
    def create_join_request(self, **kw) -> int:
        cur = self._exec(
            """INSERT INTO join_requests
               (chat_id, user_id, date, bio, source, link_name, link_url,
                link_creator_id, link_owner_id, score, reasons, status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,'pending')""",
            (
                kw["chat_id"], kw["user_id"], kw["date"], kw.get("bio"),
                kw.get("source", "unknown"), kw.get("link_name"), kw.get("link_url"),
                kw.get("link_creator_id"), kw.get("link_owner_id"),
                kw.get("score", 0),
                json.dumps(kw.get("reasons", []), ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)

    def get_join_request(self, rid: int) -> dict | None:
        return self._one("SELECT * FROM join_requests WHERE id=?", (rid,))

    def update_join_request(self, rid: int, **fields) -> None:
        allowed = {
            "status", "decided_by", "decided_at", "notify_message_id",
            "score", "reasons", "source", "link_name", "link_url",
            "link_creator_id", "link_owner_id",
        }
        sets, params = [], []
        for key, value in fields.items():
            if key not in allowed:
                raise ValueError(f"不允许更新字段：{key}")
            if key == "reasons" and not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False)
            sets.append(f"{key}=?")
            params.append(value)
        if not sets:
            return
        params.append(rid)
        self._exec(f"UPDATE join_requests SET {', '.join(sets)} WHERE id=?", params)

    def latest_pending_request(self, chat_id: int, user_id: int) -> dict | None:
        return self._one(
            "SELECT * FROM join_requests WHERE chat_id=? AND user_id=? AND status='pending' "
            "ORDER BY id DESC LIMIT 1",
            (chat_id, user_id),
        )

    def list_pending(self, chat_id: int | None = None, limit: int = 10) -> list[dict]:
        if chat_id is None:
            return self._all(
                "SELECT * FROM join_requests WHERE status='pending' "
                "ORDER BY score DESC, id ASC LIMIT ?",
                (limit,),
            )
        return self._all(
            "SELECT * FROM join_requests WHERE chat_id=? AND status='pending' "
            "ORDER BY score DESC, id ASC LIMIT ?",
            (chat_id, limit),
        )

    def count_prior_declines(self, chat_id: int, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM join_requests "
            "WHERE chat_id=? AND user_id=? AND status IN ('declined','auto_declined')",
            (chat_id, user_id),
        ).fetchone()
        return int(row["n"])

    def reconcile_pending_request(self, chat_id: int, user_id: int, ts: int) -> dict | None:
        """用户真正入群时，把对应的 pending 申请标记为 approved（可能是管理员在客户端点的）。"""
        pending = self.latest_pending_request(chat_id, user_id)
        if pending is None:
            return None
        self.update_join_request(
            pending["id"], status="approved", decided_by=0, decided_at=ts
        )
        return self.get_join_request(pending["id"])

    # ------------------------------------------------------------ events
    def add_event(self, **kw) -> int:
        cur = self._exec(
            """INSERT INTO events
               (chat_id, user_id, date, kind, source, link_name, link_url,
                link_creator_id, link_owner_id, via_join_request, actor_id, score, reasons)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                kw["chat_id"], kw["user_id"], kw["date"], kw["kind"],
                kw.get("source"), kw.get("link_name"), kw.get("link_url"),
                kw.get("link_creator_id"), kw.get("link_owner_id"),
                int(bool(kw.get("via_join_request"))), int(kw.get("actor_id") or 0),
                int(kw.get("score") or 0),
                json.dumps(kw.get("reasons", []), ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)

    def count_leaves(self, chat_id: int, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM events WHERE chat_id=? AND user_id=? AND kind='leave'",
            (chat_id, user_id),
        ).fetchone()
        return int(row["n"])

    def list_recent_events(self, chat_id: int | None = None, limit: int = 15) -> list[dict]:
        if chat_id is None:
            return self._all("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))
        return self._all(
            "SELECT * FROM events WHERE chat_id=? ORDER BY id DESC LIMIT ?",
            (chat_id, limit),
        )

    def list_user_events(self, user_id: int, limit: int = 20) -> list[dict]:
        return self._all(
            "SELECT * FROM events WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )

    def list_user_requests(self, user_id: int, limit: int = 20) -> list[dict]:
        return self._all(
            "SELECT * FROM join_requests WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )

    # ------------------------------------------------------------ invite_links
    def get_link_by_url(self, chat_id: int, link: str) -> dict | None:
        return self._one(
            "SELECT * FROM invite_links WHERE chat_id=? AND link=?", (chat_id, link)
        )

    def get_active_link_by_owner(self, chat_id: int, owner_user_id: int) -> dict | None:
        return self._one(
            "SELECT * FROM invite_links WHERE chat_id=? AND owner_user_id=? AND revoked_at=0 "
            "ORDER BY id DESC LIMIT 1",
            (chat_id, owner_user_id),
        )

    def add_invite_link(self, **kw) -> dict:
        self._exec(
            """INSERT INTO invite_links
               (chat_id, link, name, owner_user_id, creator_id, creates_join_request,
                is_primary, created_at)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(chat_id, link) DO UPDATE SET
                   name=excluded.name,
                   owner_user_id=COALESCE(excluded.owner_user_id, invite_links.owner_user_id),
                   creator_id=excluded.creator_id,
                   creates_join_request=excluded.creates_join_request,
                   is_primary=excluded.is_primary,
                   revoked_at=0""",
            (
                kw["chat_id"], kw["link"], kw.get("name"), kw.get("owner_user_id"),
                kw.get("creator_id"), int(bool(kw.get("creates_join_request", True))),
                int(bool(kw.get("is_primary", False))), int(kw.get("created_at") or 0),
            ),
        )
        return self.get_link_by_url(kw["chat_id"], kw["link"])

    def mark_link_revoked(self, chat_id: int, link: str, ts: int) -> None:
        self._exec(
            "UPDATE invite_links SET revoked_at=? WHERE chat_id=? AND link=?",
            (ts, chat_id, link),
        )

    def bump_link_stats(
        self,
        chat_id: int,
        *,
        link: str | None = None,
        owner_user_id: int | None = None,
        join_requests: int = 0,
        joins: int = 0,
        suspicious: int = 0,
    ) -> None:
        if not (join_requests or joins or suspicious):
            return
        row = None
        if link:
            row = self._one(
                "SELECT * FROM invite_links WHERE chat_id=? AND link=?", (chat_id, link)
            )
        if row is None and owner_user_id is not None:
            row = self.get_active_link_by_owner(chat_id, owner_user_id)
        if row is None:
            return
        self._exec(
            "UPDATE invite_links SET join_requests=join_requests+?, joins=joins+?, "
            "suspicious=suspicious+? WHERE id=?",
            (join_requests, joins, suspicious, row["id"]),
        )

    def list_invite_links(self, chat_id: int | None = None) -> list[dict]:
        if chat_id is None:
            return self._all("SELECT * FROM invite_links ORDER BY id DESC")
        return self._all(
            "SELECT * FROM invite_links WHERE chat_id=? ORDER BY id DESC", (chat_id,)
        )

    # ------------------------------------------------------------ blacklist
    def add_blacklist(self, user_id: int, reason: str, ts: int, added_by: int | None) -> None:
        self._exec(
            "INSERT INTO blacklist (user_id, reason, added_at, added_by) VALUES (?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET reason=excluded.reason, "
            "added_at=excluded.added_at, added_by=excluded.added_by",
            (user_id, reason or "", ts, added_by),
        )

    def remove_blacklist(self, user_id: int) -> None:
        self._exec("DELETE FROM blacklist WHERE user_id=?", (user_id,))

    def is_blacklisted(self, user_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM blacklist WHERE user_id=?", (user_id,)
        ).fetchone()
        return row is not None

    def get_blacklist(self, user_id: int) -> dict | None:
        return self._one("SELECT * FROM blacklist WHERE user_id=?", (user_id,))

    def list_blacklist(self) -> list[dict]:
        return self._all("SELECT * FROM blacklist ORDER BY added_at DESC")

    def bio_matches_banned(self, bio: str | None) -> bool:
        if not bio or not bio.strip():
            return False
        row = self.conn.execute(
            """SELECT 1 FROM users u JOIN blacklist b ON u.user_id = b.user_id
               WHERE u.bio IS NOT NULL AND u.bio != '' AND lower(u.bio) = lower(?)
               LIMIT 1""",
            (bio.strip(),),
        ).fetchone()
        return row is not None

    # ------------------------------------------------------------ quarantines
    def add_quarantine(
        self, chat_id: int, user_id: int, since: int, until: int, message_id: int = 0
    ) -> None:
        self._exec(
            "INSERT INTO quarantines (chat_id, user_id, since, until, message_id) "
            "VALUES (?,?,?,?,?) ON CONFLICT(chat_id, user_id) DO UPDATE SET "
            "since=excluded.since, until=excluded.until, message_id=excluded.message_id",
            (chat_id, user_id, since, until, message_id),
        )

    def get_quarantine(self, chat_id: int, user_id: int) -> dict | None:
        return self._one(
            "SELECT * FROM quarantines WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )

    def remove_quarantine(self, chat_id: int, user_id: int) -> None:
        self._exec(
            "DELETE FROM quarantines WHERE chat_id=? AND user_id=?", (chat_id, user_id)
        )

    def list_expired_quarantines(self, now: int) -> list[dict]:
        return self._all(
            "SELECT * FROM quarantines WHERE until <= ? ORDER BY until ASC", (now,)
        )

    # ------------------------------------------------------------ stats / export
    def stats(self, chat_id: int | None = None) -> dict:
        def scalar(sql: str, params=()) -> int:
            row = self.conn.execute(sql, params).fetchone()
            return int(row[0] or 0)

        where = " WHERE chat_id=?" if chat_id is not None else ""
        params = (chat_id,) if chat_id is not None else ()
        return {
            "users": scalar("SELECT COUNT(*) FROM users"),
            "pending": scalar(
                "SELECT COUNT(*) FROM join_requests WHERE status='pending'" + (
                    " AND chat_id=?" if chat_id is not None else ""
                ),
                params,
            ),
            "requests": scalar("SELECT COUNT(*) FROM join_requests" + where, params),
            "approved": scalar(
                "SELECT COUNT(*) FROM join_requests WHERE status='approved'" + (
                    " AND chat_id=?" if chat_id is not None else ""
                ),
                params,
            ),
            "declined": scalar(
                "SELECT COUNT(*) FROM join_requests WHERE status IN ('declined','auto_declined')"
                + (" AND chat_id=?" if chat_id is not None else ""),
                params,
            ),
            "joins": scalar(
                "SELECT COUNT(*) FROM events WHERE kind='join'" + (
                    " AND chat_id=?" if chat_id is not None else ""
                ),
                params,
            ),
            "leaves": scalar(
                "SELECT COUNT(*) FROM events WHERE kind='leave'" + (
                    " AND chat_id=?" if chat_id is not None else ""
                ),
                params,
            ),
            "suspicious": scalar(
                "SELECT COUNT(*) FROM join_requests WHERE score>=60" + (
                    " AND chat_id=?" if chat_id is not None else ""
                ),
                params,
            ),
            "blacklist": scalar("SELECT COUNT(*) FROM blacklist"),
            "personal_links": scalar(
                "SELECT COUNT(*) FROM invite_links WHERE owner_user_id IS NOT NULL AND revoked_at=0"
            ),
            "quarantining": scalar("SELECT COUNT(*) FROM quarantines"),
        }

    def export_zip(self) -> bytes:
        tables = ["users", "join_requests", "events", "invite_links", "blacklist", "quarantines"]
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for table in tables:
                cur = self.conn.execute(f"SELECT * FROM {table} ORDER BY 1")
                cols = [d[0] for d in cur.description]
                out = io.StringIO()
                out.write("﻿")  # BOM，Excel 直接打开不乱码
                writer = csv.writer(out)
                writer.writerow(cols)
                for row in cur.fetchall():
                    writer.writerow([row[c] for c in cols])
                zf.writestr(f"{table}.csv", out.getvalue().encode("utf-8"))
        return buf.getvalue()
