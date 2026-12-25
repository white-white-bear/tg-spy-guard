# -*- coding: utf-8 -*-
from spyguard.scoring import (
    Applicant,
    PROMO_PATTERNS,
    estimate_id_window,
    level_of,
    score_applicant,
)


def test_old_clean_personal_link_scores_zero():
    a = Applicant(
        user_id=123456789, username="alice", first_name="Alice",
        has_photo=True, source="personal_link", link_owner_id=1,
    )
    r = score_applicant(a)
    assert r.score == 0
    assert r.level == "低"
    assert r.reasons == []


def test_id_window_boundaries():
    assert estimate_id_window(7_999_999_999) == ("2024-09 之前（老号）", 0)
    assert estimate_id_window(8_000_000_000)[1] == 2
    assert estimate_id_window(8_199_999_999)[0] == "2024-09 至 2025-07"
    assert estimate_id_window(8_200_000_000)[0] == "2025-08 至 2025-11"
    assert estimate_id_window(8_500_000_000)[0] == "2025-11 至 2026-02"
    assert estimate_id_window(8_600_000_000)[0].startswith("2026-03")
    assert estimate_id_window(9_000_000_000)[1] == 15


def test_new_account_combo_is_high():
    a = Applicant(
        user_id=8_700_000_000, username=None, first_name="推广",
        has_photo=False, bio="加群领福利 t.me/spam", source="legacy_link",
    )
    r = score_applicant(a)
    assert r.score == 15 + 8 + 10 + 15 + 15 == 63
    assert r.level == "高"
    text = " ".join(t for _, t in r.reasons)
    for kw in ["ID 号段", "没有用户名", "没有头像", "引流", "非个人链接"]:
        assert kw in text


def test_blacklist_and_bot_cap_at_100():
    r = score_applicant(Applicant(user_id=1, blacklisted=True, is_bot=True))
    assert r.score == 100
    assert r.level == "高"


def test_prior_records_are_capped():
    a = Applicant(
        user_id=1, username="u", has_photo=True, source="personal_link",
        prior_declines=5, prior_leaves=10,
    )
    r = score_applicant(a)
    assert r.score == 30 + 16
    assert r.level == "中"


def test_bio_duplicate_of_banned():
    r = score_applicant(
        Applicant(user_id=1, username="u", has_photo=True, source="personal_link",
                  bio_matches_banned=True)
    )
    assert r.score == 25
    assert any("已封禁" in t for _, t in r.reasons)


def test_source_weights():
    base = dict(user_id=1, username="u", has_photo=True)
    assert score_applicant(Applicant(**base, source="personal_link")).score == 0
    assert score_applicant(Applicant(**base, source="legacy_link")).score == 15
    assert score_applicant(Applicant(**base, source="public_username")).score == 10
    assert score_applicant(Applicant(**base, source="unknown")).score == 10
    assert score_applicant(Applicant(**base, source="added_by_admin")).score == 0


def test_level_thresholds():
    assert level_of(29) == "低"
    assert level_of(30) == "中"
    assert level_of(59) == "中"
    assert level_of(60) == "高"


def test_promo_patterns():
    for bio in ["看 http://x", "USDT 返利", "加群 t.me/abc", "www.spam.xyz", "兼职日结"]:
        assert PROMO_PATTERNS.search(bio), bio
    for bio in ["喜欢读书", "软件工程师", "hello world"]:
        assert not PROMO_PATTERNS.search(bio), bio


def test_has_photo_unknown_does_not_add():
    r = score_applicant(Applicant(user_id=1, username="u", has_photo=None, source="personal_link"))
    assert r.score == 0
