# -*- coding: utf-8 -*-
"""五张图：新旧流程对比、群入口全景、专属链接水印、可疑度权重、ID 号段-注册窗口。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

INK = "#232323"
GREY = "#7A7A7A"
LINE = "#C9C9C2"
ACCENT = "#2B4C7E"
WARN = "#9C3D2E"
TEAL = "#1B6E5A"
BG = "#F6F6F3"
SOFT_BLUE = "#EEF1F6"
SOFT_TEAL = "#EFF4F1"
SOFT_WARN = "#FAF0EC"
SOFT_GREY = "#F4F4F1"


def _box(ax, x, y, w, h, text, fc="white", ec=LINE, tc=INK, fs=9.5,
         bold=False, lw=1.0, ls="-", zorder=2):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zorder))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, zorder=zorder + 1, linespacing=1.55,
            fontweight="bold" if bold else "normal")


def _arrow(ax, p1, p2, color=INK, lw=1.4, rad=0.0, ls="-", ms=12):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle="-|>", mutation_scale=ms,
        color=color, linewidth=lw, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", zorder=1))


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 图 1
def fig_flow_compare(path):
    """旧世界 vs 新世界：四条防线的整体效果。"""
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    ax.set_xlim(0, 10.4); ax.set_ylim(0, 6.4); ax.axis("off")

    # 左：旧世界
    ax.add_patch(FancyBboxPatch((0.15, 0.2), 4.95, 6.0,
                                boxstyle="round,pad=0.02,rounding_size=0.10",
                                facecolor=SOFT_WARN, edgecolor=WARN, lw=0.8, zorder=0))
    ax.text(2.62, 5.82, "旧世界：公开链接", ha="center", va="center",
            fontsize=11.5, color=WARN, fontweight="bold")
    _box(ax, 0.45, 4.55, 4.35, 0.85, "① 链接公开过：发在频道/网站/别的群\n→ 谁都能复制，且无痕迹", fc="white", ec=WARN, fs=8.8)
    _box(ax, 0.45, 3.15, 4.35, 0.85, "② 任何人点旧链接 / @username 申请\n→ 没有“谁带来的”这回事", fc="white", ec=WARN, fs=8.8)
    _box(ax, 0.45, 1.75, 4.35, 0.85, "③ 管理员凭感觉审批、凭感觉怀疑\n→ 骗子混入发广告，继续循环", fc="white", ec=WARN, fs=8.8)
    _arrow(ax, (2.62, 4.55), (2.62, 4.02), color=WARN)
    _arrow(ax, (2.62, 3.15), (2.62, 2.62), color=WARN)
    ax.text(2.62, 0.95, "×  抓不到分享者，也证明不了小号归属",
            ha="center", va="center", fontsize=9.6, color=WARN, fontweight="bold")
    ax.text(2.62, 0.45, "公开链接 = 无记名令牌；公开用户名 = 永久地址",
            ha="center", va="center", fontsize=8.0, color=GREY)

    # 右：新世界
    ax.add_patch(FancyBboxPatch((5.30, 0.2), 4.95, 6.0,
                                boxstyle="round,pad=0.02,rounding_size=0.10",
                                facecolor=SOFT_TEAL, edgecolor=TEAL, lw=0.8, zorder=0))
    ax.text(7.77, 5.82, "新世界：专属链接 + 审批 + 记录", ha="center", va="center",
            fontsize=11.5, color=TEAL, fontweight="bold")
    _box(ax, 5.60, 4.55, 4.35, 0.85, "① 断旧：撤销全部旧公共链接\n公开 @username → 转私有，或开全局审批", fc="white", ec=TEAL, fs=8.8)
    _box(ax, 5.60, 3.15, 4.35, 0.85, "② 水印：群员私聊 /mylink\n每人一条专属链接 u<用户ID>", fc="white", ec=TEAL, fs=8.8)
    _box(ax, 5.60, 1.75, 4.35, 0.85, "③ 设闸：新人申请 → Bot 记录来源 + 评分\n→ 审批卡片，一键批准 / 拒绝", fc="white", ec=TEAL, fs=8.8)
    _arrow(ax, (7.77, 4.55), (7.77, 4.02), color=TEAL)
    _arrow(ax, (7.77, 3.15), (7.77, 2.62), color=TEAL)
    ax.text(7.77, 0.95, "√  每条新入群都能归属到邀请人，可查、可撤销",
            ha="center", va="center", fontsize=9.6, color=TEAL, fontweight="bold")
    ax.text(7.77, 0.45, "断旧 → 设闸 → 水印 → 画像（评分只做线索）",
            ha="center", va="center", fontsize=8.0, color=GREY)

    _save(fig, path)


# ---------------------------------------------------------------- 图 2
def fig_attack_surface(path):
    """四个群入口：Bot 能看到什么、能不能溯源、怎么处置。"""
    fig, ax = plt.subplots(figsize=(8.6, 4.7))
    ax.set_xlim(0, 10.4); ax.set_ylim(0, 6.0); ax.axis("off")

    cols = [(0.15, 2.35), (2.35, 3.35), (5.70, 1.55), (7.25, 3.10)]
    headers = ["群入口", "Bot 看到什么", "能否溯源", "处置"]
    for (x, w), h in zip(cols, headers):
        _box(ax, x, 5.15, w, 0.55, h, fc=ACCENT, ec=ACCENT, tc="white", fs=9.6, bold=True, lw=0)

    rows = [
        ("公开 @username\nt.me/群名",
         "入群申请没有 invite_link\n（开了全局审批才有申请事件）",
         "×\n无来源链接",
         "转私有（推荐）\n或保留：全局审批 + 画像",
         SOFT_WARN, WARN),
        ("主邀请链接\nPrimary Link",
         "invite_link 有，但别人创建的\n链接后半段被打码成 «…»",
         "△\n只知“非个人链接”",
         "撤销旧主链接；\n新主链接不外发 + 设审批",
         SOFT_GREY, GREY),
        ("附加邀请链接\n旧公共 / 专属链接",
         "invite_link + name + creator\n（专属链接 name = u<用户ID>）",
         "√ 专属 → 持有人\n× 旧公共 → 无归属",
         "全部撤销旧链接；\n新链接只由 Bot 签发",
         SOFT_TEAL, TEAL),
        ("管理员直接拉人\n文件夹邀请链接",
         "chat_member 无 invite_link\nfrom_user 是管理员 / via_join_request",
         "√\n知道是管理员操作",
         "操作留痕；\n建议关闭文件夹链接",
         SOFT_BLUE, ACCENT),
    ]
    y = 4.15
    for name, seen, trace, action, fc, ec in rows:
        _box(ax, cols[0][0], y, cols[0][1], 0.85, name, fc=fc, ec=ec, fs=8.4, bold=True)
        _box(ax, cols[1][0], y, cols[1][1], 0.85, seen, fc="white", ec=LINE, fs=7.8)
        _box(ax, cols[2][0], y, cols[2][1], 0.85, trace, fc="white", ec=ec, fs=8.2, bold=True)
        _box(ax, cols[3][0], y, cols[3][1], 0.85, action, fc="white", ec=LINE, fs=7.9)
        y -= 1.02

    ax.text(5.2, 0.28,
            "结论：不先处理前两行，装什么机器人都堵不住；专属链接（第三行）才是可归属的新入口。",
            ha="center", va="center", fontsize=8.6, color=INK)
    _save(fig, path)


# ---------------------------------------------------------------- 图 3
def fig_watermark(path):
    """专属链接水印：从 /mylink 到审批卡片的归属链。"""
    fig, ax = plt.subplots(figsize=(8.6, 4.9))
    ax.set_xlim(0, 10.4); ax.set_ylim(0, 6.0); ax.axis("off")

    _box(ax, 0.15, 3.75, 1.80, 1.35,
         "群员 A\n（持有人）", fc=SOFT_BLUE, ec=ACCENT, fs=9.6, bold=True)
    _box(ax, 2.35, 3.75, 2.10, 1.35,
         "Bot 创建邀请链接\nname = u123456789\n需要管理员批准", fc=SOFT_TEAL, ec=TEAL, fs=8.7)
    _box(ax, 4.85, 3.75, 1.70, 1.35,
         "新人 X\n（A 的朋友）", fc="white", ec=LINE, fs=9.0)
    _box(ax, 6.95, 3.75, 3.30, 1.35,
         "chat_join_request.invite_link\n→ name = u123456789\n→ 归属：持有人 A（ID 123456789）",
         fc=SOFT_TEAL, ec=TEAL, fs=8.4)

    _arrow(ax, (1.95, 4.42), (2.35, 4.42), color=ACCENT)
    ax.text(2.15, 4.85, "/mylink", ha="center", va="center", fontsize=8.2, color=ACCENT)
    _arrow(ax, (4.45, 4.42), (4.85, 4.42), color=ACCENT)
    ax.text(4.65, 4.85, "转发", ha="center", va="center", fontsize=8.2, color=ACCENT)
    _arrow(ax, (6.55, 4.42), (6.95, 4.42), color=ACCENT)
    ax.text(6.75, 4.85, "点链接申请", ha="center", va="center", fontsize=8.2, color=ACCENT)

    _box(ax, 0.15, 1.25, 10.10, 1.75,
         "审批卡片直接写明来源\n"
         "来源：个人专属链接 → 持有人 @A（ID 123456789），链接名 u123456789\n"
         "→ 进来的是正常朋友：批准，归属记在 A 名下\n"
         "→ 进来的是骗子：链接就是水印 → 定位到 A 的链接被泄露 → /revoke 撤销该链接\n"
         "→ A 自己开小号、走自己的链接：同样归属到 A（强线索，不是铁证）",
         fc="white", ec=ACCENT, fs=8.6)

    _box(ax, 0.15, 0.15, 10.10, 0.85,
         "边界：旧公共链接（早已公开）无法归属；公开 @username 加入没有 invite_link；"
         "管理员/其他管理员创建的链接只能算「非个人链接」。",
         fc=SOFT_WARN, ec=WARN, fs=8.2)
    _save(fig, path)


# ---------------------------------------------------------------- 图 4
def fig_scoring(path):
    """可疑度评分：权重与阈值。"""
    items = [
        ("黑名单（+机器人）", 100, WARN),
        ("Bio 与已封禁账号相同", 25, WARN),
        ("ID 号段：2026-03 后注册", 15, "#B8742A"),
        ("Bio 含链接 / 引流词", 15, "#B8742A"),
        ("经旧公共链接（非个人链接）", 15, "#B8742A"),
        ("曾被拒绝：每次 +15（上限 30）", 15, "#B8742A"),
        ("无来源链接（公开用户名/直加）", 10, TEAL),
        ("没有头像", 10, TEAL),
        ("没有用户名", 8, TEAL),
        ("历史进退群：每次 +8（上限 16）", 8, TEAL),
    ]
    labels = [x[0] for x in items][::-1]
    vals = [x[1] for x in items][::-1]
    cols = [x[2] for x in items][::-1]

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    y = np.arange(len(labels))
    ax.barh(y, vals, color=cols, height=0.62, zorder=3)
    for yi, v in zip(y, vals):
        ax.text(v + 1.2, yi, f"＋{v}", va="center", ha="left",
                fontsize=8.3, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.6)
    ax.set_xlim(0, 112)
    ax.set_xlabel("分值（叠加后封顶 100）", fontsize=8.8, color=GREY)
    ax.tick_params(axis="x", labelsize=8, colors=GREY)
    ax.grid(axis="x", color="#E4E4DE", linewidth=0.6, zorder=0)
    for v, label, c in [(30, "30 中", "#B8742A"), (60, "60 高", WARN), (80, "80 自动拒绝", WARN)]:
        ax.axvline(v, color=c, linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
        ax.text(v + 0.8, len(labels) - 0.25, label, color=c, fontsize=8.2,
                va="center", ha="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    _save(fig, path)


# ---------------------------------------------------------------- 图 5
def fig_id_age(path):
    """用户 ID 号段 → 预估注册窗口（2026-12 基准）。"""
    # 窗口起止（十进制年）：
    # <8.0B: ≤2024-09 ；8.0–8.2B: 2024-09–2025-07 ；8.2–8.5B: 2025-08–2025-11
    # 8.5–8.6B: 2025-11–2026-02 ；≥8.6B: 2026-03–今
    x = [7.80, 8.00, 8.00, 8.20, 8.20, 8.50, 8.50, 8.60, 8.60, 8.75]
    start = [2024.0, 2024.0, 2024.67, 2024.67, 2025.58, 2025.58, 2025.83, 2025.83, 2026.17, 2026.17]
    end = [2024.67, 2024.67, 2025.58, 2025.58, 2025.83, 2025.83, 2026.08, 2026.08, 2026.96, 2026.96]

    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    ax.fill_between(x, start, end, step=None, color=SOFT_TEAL, alpha=0.9, zorder=1)
    ax.plot(x, start, drawstyle="steps-post", color=TEAL, linewidth=1.8, zorder=3)
    ax.plot(x, end, color=GREY, linewidth=1.0, linestyle=":", zorder=3)

    ax.set_xlim(7.80, 8.76)
    ax.set_ylim(2024.35, 2027.25)
    ax.set_xticks([8.0, 8.2, 8.5, 8.6, 8.7])
    ax.set_xticklabels(["8.0B", "8.2B", "8.5B", "8.6B", "8.7B"], fontsize=8.6)
    ax.set_yticks([2024.67, 2025.33, 2025.83, 2026.17, 2026.83])
    ax.set_yticklabels(["2024-09", "2025-04", "2025-11", "2026-03", "2026-10"], fontsize=8.4)
    ax.set_xlabel("Telegram 用户 ID", fontsize=8.8, color=GREY)
    ax.set_ylabel("预估注册时间（窗口）", fontsize=8.8, color=GREY)
    ax.grid(color="#E7E7E1", linewidth=0.6, zorder=0)
    ax.axhline(2026.96, color=WARN, linewidth=0.9, linestyle="--", alpha=0.8)
    ax.text(7.81, 2026.99, "今天 2026-12", fontsize=8, color=WARN, va="bottom")

    notes = [
        (7.90, 2024.05, "≤2024-09\n（老号）"),
        (8.10, 2024.98, "2024-09 →\n2025-07"),
        (8.35, 2025.05, "2025-08 →\n2025-11"),
        (8.55, 2025.30, "2025-11 →\n2026-02"),
        (8.675, 2025.95, "2026-03 之后\n（不足 1 年）"),
    ]
    for nx, ny, t in notes:
        ax.text(nx, ny, t, ha="center", va="center", fontsize=8.2, color=INK,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=LINE, lw=0.6, alpha=0.92))

    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.text(0.995, 0.02, "ID 不严格单调（靓号/拍卖号）；误差约 ±1–4 个月；只作线索",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7.8, color=GREY)
    _save(fig, path)


ALL = [
    ("fig1_flow_compare.png", fig_flow_compare),
    ("fig2_attack_surface.png", fig_attack_surface),
    ("fig3_watermark.png", fig_watermark),
    ("fig4_scoring.png", fig_scoring),
    ("fig5_id_age.png", fig_id_age),
]
