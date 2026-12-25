# -*- coding: utf-8 -*-
"""可疑度评分：纯函数，不碰网络、不碰数据库。

重要：所有分数都只是「线索」，不是「证据」。
Telegram 不提供手机号 / 设备 / IP，不能用评分证明“小号属于某个群员”。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# 用户 ID 号段 → 预估注册窗口。2026-12 快照，来源 tg_account_age v3.20（检索所得）。
# ID 不严格单调（靓号/拍卖号），误差约 ±1–4 个月，只能当线索。
ID_WINDOWS: list[tuple[int, str, int]] = [
    (8_600_000_000, "2026-03 之后（不足 1 年）", 15),
    (8_500_000_000, "2025-11 至 2026-02", 10),
    (8_200_000_000, "2025-08 至 2025-11", 5),
    (8_000_000_000, "2024-09 至 2025-07", 2),
]
ID_OLD_LABEL = "2024-09 之前（老号）"

PROMO_PATTERNS = re.compile(
    r"(t\.me/|https?://|www\.|\.com|\.net|\.xyz|"
    r"广告|推广|引流|兼职|返利|加群|合作|代理|接单|刷单|博彩|色情|福利|"
    r"usdt|crypto|airdrop|dating|casino|betting|loan|earn\s*money)",
    re.IGNORECASE,
)


@dataclass
class Applicant:
    """审批时的申请人快照。"""

    user_id: int
    username: str | None = None
    first_name: str = ""
    last_name: str | None = None
    language_code: str | None = None
    is_premium: bool = False
    is_bot: bool = False
    bio: str | None = None
    has_photo: bool | None = None           # None = 未知
    source: str = "unknown"                 # personal_link | legacy_link | public_username | added_by_admin | unknown
    link_name: str | None = None
    link_url: str | None = None
    link_creator_id: int | None = None
    link_owner_id: int | None = None
    prior_declines: int = 0
    prior_leaves: int = 0
    blacklisted: bool = False
    bio_matches_banned: bool = False


@dataclass
class ScoreResult:
    score: int
    level: str                              # 高 / 中 / 低
    reasons: list[tuple[int, str]] = field(default_factory=list)

    def reasons_json(self) -> list[list]:
        return [[int(w), t] for w, t in self.reasons]


def level_of(score: int) -> str:
    if score >= 60:
        return "高"
    if score >= 30:
        return "中"
    return "低"


def estimate_id_window(user_id: int) -> tuple[str, int]:
    """根据用户 ID 号段给一个保守的注册窗口 + 风险分。"""
    for threshold, label, weight in ID_WINDOWS:
        if user_id >= threshold:
            return label, weight
    return ID_OLD_LABEL, 0


def score_applicant(a: Applicant) -> ScoreResult:
    """返回 0–100 的可疑度 + 逐项理由。"""
    reasons: list[tuple[int, str]] = []

    def add(weight: int, text: str) -> None:
        if weight:
            reasons.append((int(weight), text))

    if a.is_bot:
        add(100, "账号是机器人（is_bot）")
    if a.blacklisted:
        add(100, "在黑名单中")
    if a.bio_matches_banned:
        add(25, "个人简介与已封禁账号相同")

    label, weight = estimate_id_window(a.user_id)
    if weight:
        add(weight, f"ID 号段预估注册于 {label}")
    if not a.username:
        add(8, "没有用户名")
    if a.has_photo is False:
        add(10, "没有头像")
    if a.bio and PROMO_PATTERNS.search(a.bio):
        add(15, "个人简介含链接或引流词")

    if a.source == "legacy_link":
        add(15, "经非个人链接（旧公共链接 / 他人创建的链接）")
    elif a.source == "public_username":
        add(10, "没有来源链接（公开用户名 / 直接加入）")
    elif a.source == "unknown":
        add(10, "来源未知")

    if a.prior_declines:
        add(min(30, 15 * a.prior_declines), f"曾被拒绝 {a.prior_declines} 次")
    if a.prior_leaves:
        add(min(16, 8 * a.prior_leaves), f"历史进退群 {a.prior_leaves} 次")

    score = min(100, sum(w for w, _ in reasons))
    return ScoreResult(score=score, level=level_of(score), reasons=reasons)
