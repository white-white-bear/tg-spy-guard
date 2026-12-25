# -*- coding: utf-8 -*-
import io
import zipfile

from spyguard.db import Database


def make_db():
    return Database(":memory:")


def test_upsert_user_insert_then_update():
    db = make_db()
    db.upsert_user(user_id=1, ts=100, username="a", first_name="A", has_photo=True,
                   id_window="w", status="applicant", score=10, reasons=[[10, "x"]])
    u = db.get_user(1)
    assert u["username"] == "a" and u["has_photo"] is True and u["score"] == 10
    assert u["reasons"] == [[10, "x"]]
    db.upsert_user(user_id=1, ts=200, username="a2", first_name="A", status="member", score=20)
    u = db.get_user(1)
    assert u["username"] == "a2" and u["status"] == "member" and u["score"] == 20
    assert u["first_seen"] == 100 and u["last_seen"] == 200
    assert u["has_photo"] is True  # 未传就不覆盖


def test_join_request_lifecycle():
    db = make_db()
    rid = db.create_join_request(chat_id=-1, user_id=5, date=100, bio="b",
                                 source="legacy_link", score=20, reasons=[[20, "r"]])
    row = db.get_join_request(rid)
    assert row["status"] == "pending" and row["reasons"] == [[20, "r"]]
    rid2 = db.create_join_request(chat_id=-1, user_id=6, date=101, source="personal_link", score=90)
    pending = db.list_pending(-1)
    assert [r["id"] for r in pending] == [rid2, rid]  # 按分数降序
    rec = db.reconcile_pending_request(-1, 5, 150)
    assert rec["status"] == "approved" and rec["decided_by"] == 0
    assert db.latest_pending_request(-1, 5) is None
    db.update_join_request(rid, status="declined", decided_by=42, decided_at=160)
    assert db.get_join_request(rid)["decided_by"] == 42
    assert db.count_prior_declines(-1, 5) == 1


def test_events_and_leaves():
    db = make_db()
    db.add_event(chat_id=-1, user_id=5, date=1, kind="join", source="personal_link", score=5)
    db.add_event(chat_id=-1, user_id=5, date=2, kind="leave")
    db.add_event(chat_id=-1, user_id=5, date=3, kind="join")
    assert db.count_leaves(-1, 5) == 1
    recent = db.list_recent_events(-1, limit=10)
    assert len(recent) == 3 and recent[0]["kind"] == "join"
    assert len(db.list_user_events(5)) == 3


def test_invite_links_and_stats():
    db = make_db()
    db.add_invite_link(chat_id=-1, link="https://t.me/+a", name="u5", owner_user_id=5,
                       creator_id=999, creates_join_request=True, created_at=10)
    assert db.get_active_link_by_owner(-1, 5)["name"] == "u5"
    db.bump_link_stats(-1, link="https://t.me/+a", join_requests=1, suspicious=1)
    db.bump_link_stats(-1, owner_user_id=5, joins=1)
    row = db.get_link_by_url(-1, "https://t.me/+a")
    assert row["join_requests"] == 1 and row["joins"] == 1 and row["suspicious"] == 1
    db.mark_link_revoked(-1, "https://t.me/+a", 99)
    assert db.get_active_link_by_owner(-1, 5) is None
    # 同一条链接再次登记会恢复
    db.add_invite_link(chat_id=-1, link="https://t.me/+a", name="u5", owner_user_id=5,
                       creator_id=999, creates_join_request=True, created_at=100)
    assert db.get_active_link_by_owner(-1, 5)["revoked_at"] == 0


def test_blacklist_and_bio_match():
    db = make_db()
    db.upsert_user(user_id=7, ts=1, first_name="bad", bio="同一个引流简介")
    db.add_blacklist(7, "spam", 10, 1)
    assert db.is_blacklisted(7)
    assert db.bio_matches_banned("同一个引流简介")
    assert db.bio_matches_banned("  同一个引流简介 ")
    assert not db.bio_matches_banned("other")
    assert not db.bio_matches_banned(None)
    db.remove_blacklist(7)
    assert not db.is_blacklisted(7)
    assert not db.bio_matches_banned("同一个引流简介")


def test_quarantines():
    db = make_db()
    db.add_quarantine(-1, 5, 100, 700, 55)
    assert db.get_quarantine(-1, 5)["message_id"] == 55
    assert db.list_expired_quarantines(699) == []
    assert len(db.list_expired_quarantines(700)) == 1
    db.remove_quarantine(-1, 5)
    assert db.get_quarantine(-1, 5) is None


def test_stats_and_export_zip():
    db = make_db()
    db.upsert_user(user_id=5, ts=1, first_name="A")
    db.create_join_request(chat_id=-1, user_id=5, date=10, source="legacy_link", score=70)
    db.add_event(chat_id=-1, user_id=5, date=11, kind="join", score=70)
    st = db.stats(-1)
    assert st["pending"] == 1 and st["suspicious"] == 1 and st["joins"] == 1
    data = db.export_zip()
    assert data[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = set(zf.namelist())
        assert {"users.csv", "join_requests.csv", "events.csv",
                "invite_links.csv", "blacklist.csv"} <= names
        users_csv = zf.read("users.csv").decode("utf-8")
        assert "﻿" in users_csv and "first_name" in users_csv
