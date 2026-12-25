# -*- coding: utf-8 -*-
from spyguard import formatting as F


def test_fmt_time_shifts_timezone():
    assert F.fmt_time(0, 8) == "1970-01-01 08:00"
    assert F.fmt_time(0, 0) == "1970-01-01 00:00"


def test_display_user_fallbacks():
    assert "（无用户名）" in F.display_user({"user_id": 5, "first_name": "无名"})
    assert "@alice" in F.display_user({"user_id": 5, "username": "alice"})
    assert "ID 5" in F.display_user(None, 5)


def test_display_source_variants():
    assert "持有人 @carol" in F.display_source(
        "personal_link", link_name="u1", link_owner_id=2, owner={"user_id": 2, "username": "carol"}
    )
    assert "持有人 ID 2" in F.display_source("personal_link", link_owner_id=2)
    assert "旧公共链接" in F.display_source("legacy_link", link_name="old", link_url="https://t.me/+x")
    assert "公开 @username" in F.display_source("public_username")
    assert "管理员直接拉入" in F.display_source("added_by_admin")
    assert "未知" in F.display_source("unknown")


def test_pending_card_contents():
    req = {
        "id": 3, "user_id": 8_700_000_001, "score": 63, "date": 1_798_000_000,
        "bio": "加群领福利", "source": "legacy_link", "link_name": "old-public",
        "link_url": "https://t.me/+OLD", "link_owner_id": None,
        "reasons": [[15, "ID 号段"], [15, "旧公共链接"]],
    }
    user = {"user_id": 8_700_000_001, "first_name": "福利", "username": None}
    text = F.pending_card(req, user, None, 8)
    assert "入群申请 #3" in text
    assert "63/100（高）" in text
    assert "＋15 ID 号段" in text
    assert "非个人链接" in text
    assert "无用户名" in text


def test_reasons_lines_empty_and_values():
    assert "无风险项" in F.reasons_lines([])
    assert "＋8 没有用户名" in F.reasons_lines([[8, "没有用户名"]])


def test_whois_card_handles_empty():
    text = F.whois_card({"user": {"user_id": 9, "status": "unknown"}, "user_id": 9,
                         "blacklisted": False, "requests": [], "events": [], "links": []}, 8)
    assert "ID 9" in text and "（无）" in text


def test_stats_text():
    text = F.stats_text({"users": 1, "pending": 2, "requests": 3, "approved": 1,
                         "declined": 2, "joins": 1, "leaves": 0, "suspicious": 1,
                         "blacklist": 0, "personal_links": 4, "quarantining": 0})
    assert "待审批：2" in text and "有效专属链接：4" in text


def test_keyboards():
    kb = F.pending_keyboard(12, 345)
    cbs = [b.callback_data for row in kb.inline_keyboard for b in row]
    assert cbs == ["approve:12", "decline:12", "whois:345"]
    kb2 = F.pending_list_keyboard([{"id": 1}, {"id": 2}])
    assert len(kb2.inline_keyboard) == 2
    assert F.pending_list_keyboard([]) is None
    assert F.verify_keyboard(77).inline_keyboard[0][0].callback_data == "verify:77"
