# -*- coding: utf-8 -*-
"""报告正文：封面 + 九章 + 四个附录（代码清单在构建时直接读取 spyguard/ 源文件）。"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

COVER = [
    ("spacer", {"h": 46}),
    ("cover_title", "Telegram 群<br>防骗子与溯源方案"),
    ("spacer", {"h": 10}),
    ("cover_sub", "公开群被旧链接反复渗透：<br>可行性边界、四层防线与可部署机器人"),
    ("cover_rule", None),
    ("cover_meta", "v0.1 ｜ 2026-12-25 ｜ 代码与文档：github.com/white-white-bear/tg-spy-guard"),
    ("spacer", {"h": 26}),
    ("cover_note",
     "证据分级（全文通用）：\n"
     "【文档】Telegram Bot API 官方文档（core.telegram.org/bots/api，2026-12-25 抓取，Bot API 10.x）\n"
     "【检索】公开资料检索：用户 ID 号段 → 注册窗口（误差 ±1–4 个月）\n"
     "【模型】本文设计的方案、数据模型与评分权重（工作模型，不是 Telegram 官方结论）\n"
     "【演示】离线 FakeBot 产生的样例卡片与数字，不构成真实群数据\n\n"
     "本报告不构成法律意见。涉及成员数据时请遵守所在地法律，并在群公告中告知成员。"),
]

BLOCKS = [
    # ============================================================ 先读这一页
    ("h1", "先读这一页"),
    ("callout",
     "一句话：你真正能拿到的不是“抓出卧底”，而是“把入口换成可归属的专属链接 + 所有入群走审批”。"
     "旧公共链接只能作废，不能追溯；新体系里谁再往外漏链接，链接上会写着是谁的。"),
    ("p",
     "你的问题里其实混着两个目标：<b>(a)</b> 找出“哪个人”在把链接漏出去 / 开小号；"
     "<b>(b)</b> 阻止骗子继续从旧公共链接进来发广告。它们的可行性完全不同，先把它们拆开："),
    ("table", {
        "header": ["你的想法", "判定", "依据", "本方案怎么回应"],
        "widths": [0.27, 0.11, 0.34, 0.28],
        "rows": [
            ["追踪“谁把公开链接分享出去”", "❌ 做不到",
             "邀请链接是<b>无记名令牌</b>，Telegram 不记录分享链；公开 @username 更没有“持有者”概念【文档】",
             "停止在这条路上花时间；改为断旧 + 只发专属链接"],
            ["追踪“每个新进来的人用了哪条链接”", "✅ 做得到",
             "Bot 当管理员可收 chat_join_request / chat_member，里面有 invite_link（名称/创建者/链接）【文档】",
             "审批机器人：每笔申请记录来源并推卡片"],
            ["“一人一条专属链接”抓泄密者 / 小号", "✅ 只对新链接有效",
             "name = u&lt;用户ID&gt; 把链接和持有人绑定；旧公共链接无法归属【模型】",
             "/mylink + 水印规则 + /links 统计 + /revoke"],
            ["证明“某新号 = 某群员的小号”", "❌ 只能给线索",
             "拿不到手机号/设备/IP；用户 ID 号段只能估算注册窗口【检索】",
             "可疑度评分 + 人工审批，不作“定罪”"],
        ],
        "caption": "表 0-1 四个想法的可行性判定（详细论证见第一、二章）",
    }),
    ("h2", "关键反转：骗子不一定需要卧底"),
    ("p",
     "你怀疑群里有“卧底”，但对方走的是<b>已经公开过的链接</b>。公开链接一旦贴出去，"
     "看到你发帖的人、转发过它的人、爬取公开链接目录的采集器、群里存过它的人，都持有这条链接——"
     "根本不需要一个内鬼。公开群还有第二条永久入口：<span class=\"mono\">t.me/群名</span>（@username）。"),
    ("p",
     "所以正确的顺序不是“先抓内鬼”，而是四层：<b>① 断旧</b>（撤销旧链接；@username 转私有或开全局审批；"
     "关掉普通成员的邀请权限）→ <b>② 设闸</b>（入群审批 + 机器人审批卡片）→ "
     "<b>③ 水印</b>（每人一条专属链接，新成员可归属到邀请人）→ <b>④ 画像</b>（可疑度评分，辅助人工判断）。"
     "在新体系里，谁再往外漏链接，链接本身就是水印。"),
    ("h2", "这次交付了什么"),
    ("li", [
        "<b>可运行的机器人</b> <span class=\"mono\">spyguard</span>（Python + python-telegram-bot 22.8 + SQLite）："
        "入群审批、来源溯源、个人专属链接、可疑度评分、黑名单、可选新成员验证、CSV 导出。52 个测试全部通过，离线演示可跑。",
        "<b>上线操作清单</b> <span class=\"mono\">docs/操作清单.md</span>：公开群必须先做的群设置步骤（撤销旧链接、处理 @username、关成员邀请权限、机器人权限）。",
        "<b>部署与运维</b> <span class=\"mono\">docs/部署与运维.md</span>：本地 / Docker / 自启 / 配置项 / 排错 / 端到端验收。",
        "<b>本 PDF 报告</b> + GitHub 仓库 <span class=\"mono\">white-white-bear/tg-spy-guard</span>（代码、文档、报告）。",
    ]),
    ("h2", "你现在要做的三件事"),
    ("nl", [
        "打开 Telegram → 群设置 → 邀请链接：把<b>所有公开过的旧链接</b>逐条撤销。",
        "处理公开群入口：<b>转私有</b>（推荐）或在群里打开全局「Approve new members / 新成员需管理员批准」。",
        "跟 @BotFather 建机器人 → 设管理员（邀请用户/删除消息/封禁用户/管理群聊）→ 填 <span class=\"mono\">.env</span> 启动 → 群里和私聊各发一次 <span class=\"mono\">/id</span> 拿两个 ID。",
    ]),
    ("small",
     "后文的使用建议：想直接动手 → 第四章 + docs/操作清单.md；想理解为什么 → 第一、二章；"
     "想知道机器人和评分怎么运作 → 第五、六、七章；代码逐文件清单在附录 B。"),

    # ============================================================ 第一章
    ("h1", "第一章 问题解剖：为什么“抓卧底”抓不到"),
    ("h2", "1.1 事件重述"),
    ("p",
     "你建了一个 Telegram 群，为了方便找志同道合的人，把群链接公布出去。群有了规模后，"
     "你把链接设成“有条件”（审批），但怀疑群里有骗子，有组织地通过你发布过的公共链接进来发广告。"
     "于是你想追踪：是哪个群员把链接分享出去的？或者谁自己开了小号进来？"),
    ("p",
     "把这件事拆成两个互不相同的目标：<b>(a) 找出泄密/养小号的人</b>；<b>(b) 阻止骗子继续进群</b>。"
     "目标 (b) 的技术路径与目标 (a) 不同——而且 (b) 必须先做，因为渠道不换，抓到谁都没用。"),
    ("h2", "1.2 第一性拆解：一条链接到底是什么"),
    ("p",
     "一条 Telegram 邀请链接（<span class=\"mono\">t.me/+hash</span>）本质上是一个<b>不记名令牌</b>："
     "持有它的人就能申请进群。链接里没有持有人信息，Telegram 的服务器也不记录“谁复制过它 / 转发过它”。"
     "公开用户名 <span class=\"mono\">t.me/群名</span> 更是一个永久地址，谁搜到都能点。【文档】"),
    ("li", [
        "<b>分享链不可观测</b>：没有任何 Bot API、客户端功能或日志会告诉你“某条链接被谁转发了”。"
        "因此“追踪是谁分享的公共链接”在协议层就没有数据可查。",
        "<b>入群来源只到“链接”这一层</b>：机器人能知道申请人用了哪条邀请链接"
        "（invite_link 的 name / creator / link 字段），但不能知道链接是谁交到对方手上的。",
        "<b>账号归属不可证明</b>：Bot API 不提供手机号、设备指纹、IP。用户 ID 号段只能估算注册时间"
        "（公开拟合误差约 ±1–4 个月）【检索】。",
        "<b>不可逆</b>：已经公开的旧链接无法召回；只能撤销作废，让后来的人用不了它。",
    ]),
    ("p",
     "所以准确的可行性结论是：<b>能追踪“每条入群用的是哪条链接”；不能追踪“旧链接由谁分享”；"
     "能用水印链接抓未来的泄露源；不能反向追查已经公开的旧链接。</b>"),
    ("h2", "1.3 为什么“抓内鬼”可能是伪问题"),
    ("p",
     "如果泄密路径是你自己发布过的公共链接，那么持有这条链接的可能是：看到你发帖的任何人、"
     "转发过它的人、采集公开链接的爬虫、已经在群里的人。不需要一个“卧底”在群里，"
     "骗子也能每次都从旧链接进来。盯着群成员找内鬼，可能永远找不到——因为对方根本不在群里。"),
    ("p",
     "更有效的思路是：<b>把“公开令牌”换成“个人令牌”</b>。旧链接全部作废之后，"
     "新进来的人只能走某位成员的专属链接；那时链接泄露 = 持有人可定位，"
     "“抓内鬼”才从一个无解的问题变成一个可操作的问题（第六、七章）。"),
    ("h2", "1.4 一个反直觉的判断"),
    ("callout",
     "“没有来源链接”本身就是一种来源信息。机器人收到入群申请时如果 invite_link 为空，"
     "说明对方走的是公开 @username / 直接申请。在已经关闭公开入口的群里，这是一个需要重点审查的信号"
     "——本方案给这类申请 +10 分。"),
    ("p",
     "同理，一条链接如果“不是本机器人签发的个人专属链接”，它的出现在“只发专属链接”的新体系里本身就可疑"
     "（+15 分）。这也解释了为什么“先断旧”是前提：旧链接不撤销，所有人都在 +15 的同一堆里，信号就被淹没了。"),

    # ============================================================ 第二章
    ("h1", "第二章 Telegram 机制拆解（官方文档）"),
    ("small", "本章所有字段、权限与限制来自 Telegram Bot API 官方文档（2026-12-25 抓取，版本 10.x）；标注【文档】。"),
    ("h2", "2.1 四个入口，机器人眼里的四种样子"),
    ("p",
     "群里进人的方式不止一种；机器人能不能溯源，取决于这个入口是否留下 invite_link。"
     "图 2-1 与表 2-1 是后面一切方案的基础。"),
    ("img", {"path": "figures/fig2_attack_surface.png",
             "caption": "图 2-1 四个群入口：Bot 看到什么、能否溯源、怎么处置【文档】"}),
    ("table", {
        "header": ["入口", "机器人收到的事件", "invite_link", "来源分类", "备注"],
        "widths": [0.22, 0.21, 0.24, 0.15, 0.18],
        "rows": [
            ["附加邀请链接（Bot 创建的专属）", "chat_join_request / chat_member",
             "有：完整 URL + name + creator", "personal_link", "name = u&lt;用户ID&gt;，本方案水印"],
            ["附加 / 主邀请链接（群主/其他管理员创建）", "chat_join_request / chat_member",
             "有，但链接后半段被打码成 «…»；name、creator 仍在", "legacy_link", "机器人只能撤销自己创建的链接"],
            ["公开 @username（开了全局审批）", "chat_join_request",
             "无（invite_link 是可选字段）", "public_username", "只能靠审批 + 画像"],
            ["公开 @username（未开全局审批）", "chat_member（join）",
             "无；via_join_request 为空", "public_username", "直接入群，只有事后记录"],
            ["管理员直接拉人", "chat_member",
             "无；from_user 是管理员", "added_by_admin", "操作留痕，风险 0"],
            ["无链接直接申请、被批准后入群", "chat_member；via_join_request=true",
             "无", "public_username", "说明是直连申请"],
        ],
        "caption": "表 2-1 六种入群情形在机器人眼里的字段差异【文档】",
    }),
    ("h2", "2.2 两个关键事件"),
    ("h3", "chat_join_request（入群申请）"),
    ("p",
     "当群启用了入群审批（全局开关，或链接的「Request admin approval」），有人申请时机器人会收到它。"
     "机器人必须拥有 <span class=\"mono\">can_invite_users</span> 管理员权限才能收到。【文档】"),
    ("table", {
        "header": ["字段", "说明", "本方案用途"],
        "widths": [0.18, 0.52, 0.30],
        "rows": [
            ["chat", "目标群", "按 GUARD_CHAT_ID 过滤"],
            ["from", "申请人 User 对象：id / username / first_name / language_code / is_premium 等", "用户档案与评分"],
            ["user_chat_id", "与申请人的私聊 ID；机器人在 5 分钟内可发消息", "未使用"],
            ["date", "申请时间（Unix 秒）", "时间线"],
            ["bio", "个人简介（可选）", "引流词检测；与封禁账号 Bio 比对"],
            ["invite_link", "ChatInviteLink（可选）：所用邀请链接", "<b>来源溯源的核心</b>"],
            ["query_id", "Bot API 10.1 新增；仅 guard bot 场景有值", "v0.1 未使用"],
        ],
        "caption": "表 2-2 ChatJoinRequest 字段与本方案用途【文档】",
    }),
    ("h3", "ChatMemberUpdated（chat_member 更新）"),
    ("p",
     "成员状态变化时触发。机器人必须是群管理员，并且在 getUpdates 的 allowed_updates 里显式包含 "
     "<span class=\"mono\">chat_member</span>（本方案已在 app.py 中固定）。关键字段："),
    ("li", [
        "<span class=\"mono\">invite_link</span>（可选）：用户是通过哪条邀请链接加入的——"
        "文档注明 <b>for joining by invite link events only</b>，即只在“经邀请链接加入”时出现。",
        "<span class=\"mono\">via_join_request</span>（可选）：True 表示用户是“没有使用邀请链接、直接发申请”被批准后加入的"
        "（公开 @username 路径）。",
        "<span class=\"mono\">via_chat_folder_invite_link</span>（可选）：通过聊天文件夹邀请链接加入。",
        "<span class=\"mono\">old_chat_member / new_chat_member</span>：状态迁移来源；本方案用它识别入群、退群、封禁、解封。",
    ]),
    ("h2", "2.3 四个坑与对策"),
    ("card", {"compact": True, "warn": True, "title": "坑 1：invite_link 是可选字段", "lines": [
        "通过公开 @username 加入 / 直接申请的人，事件里<b>没有</b> invite_link。这不是机器人写错了，是协议没有这个数据。",
        "对策：来源记为 public_username，评分 +10；更根本的是在操作清单里把 @username 入口处理掉（转私有，或全局审批 + 画像）。",
    ]}),
    ("card", {"compact": True, "warn": True, "title": "坑 2：别人创建的链接 URL 会被打码", "lines": [
        "Telegram 对“不是本机器人创建”的邀请链接，把链接后半段替换成 «…»；但 name 与 creator 仍然返回。",
        "对策：只有<b>本机器人创建且登记在 invite_links 表里</b>的 u&lt;id&gt; 链接才算 personal_link；其余一律 legacy_link。"
        "别的管理员手工创建一条名字叫 u123456789 的链接，也不会被误认成水印。",
    ]}),
    ("card", {"compact": True, "warn": True, "title": "坑 3：审批通过后的 join 事件不一定带链接", "lines": [
        "管理员批准后，chat_member 事件里 invite_link 可能为空（via_join_request 也只能说明“直接申请”）。",
        "对策：以 chat_join_request 的申请记录为准。用户真正入群时，把对应的 pending 申请对账为 approved 并<b>继承来源</b>"
        "（service.py 的 reconcile_pending_request）——管理员在客户端手点同意也能对上账。",
    ]}),
    ("card", {"compact": True, "warn": True, "title": "坑 4：机器人只能撤销自己创建的链接；全局审批只能客户端开", "lines": [
        "revokeChatInviteLink 文档写明 “created by the bot”；旧链接只能群主在 Telegram 客户端手动撤销。",
        "群的「Approve new members」是聊天设置，没有对应的 Bot API。对策：操作清单第一步由人手完成；"
        "新的专属链接由机器人创建，以后可一键 /revoke。",
    ]}),
    ("h2", "2.4 机器人需要的权限"),
    ("table", {
        "header": ["管理员权限", "对应能力", "是否必需"],
        "widths": [0.28, 0.52, 0.20],
        "rows": [
            ["管理员身份（任意权限）", "接收 chat_member；getChatMember 查管理员 / 成员身份", "必需"],
            ["邀请用户 can_invite_users", "接收 chat_join_request；approve / decline；创建 / 撤销专属链接", "必需"],
            ["删除消息 Delete Messages", "/blacklist 时封禁并清理其消息", "建议"],
            ["封禁用户 Ban Users", "banChatMember；quarantine 的禁言 / 移出", "建议（开 quarantine 则必需）"],
            ["管理群聊 Manage Chat", "部分客户端把它列为接收成员事件的前提，一并勾选更稳", "建议"],
        ],
        "caption": "表 2-3 权限清单（按需给最小集合）【文档】",
    }),
    ("h2", "2.5 新近能力（记录，不依赖）"),
    ("p",
     "抓取到的 10.x 文档里出现了 <b>guard bot</b> 机制：被指派为群 guard_bot 的机器人会收到带 "
     "<span class=\"mono\">query_id</span> 的入群申请，并可在 10 秒内用 "
     "<span class=\"mono\">answerChatJoinRequestQuery</span> 直接裁决（approve / decline / queue），"
     "或用 <span class=\"mono\">sendChatJoinRequestWebApp</span> 弹一个 Mini App 给申请人（可做真人验证 / 答题）。"
     "本方案 v0.1 没有依赖它：需要把机器人指定为 guard bot，而且 10 秒时限对自托管 + 代理环境不够稳。"
     "它被列为 v0.2 的候选增强（第九章）。"),

    # ============================================================ 第三章
    ("h1", "第三章 方案总览：四层防线"),
    ("p",
     "四层不是四个可选的并列项：<b>L1 断旧不做，后面全白做</b>（骗子仍从旧链接进来）；"
     "<b>L2 不做，L3 发挥不了</b>（没有审批，申请记录就是残缺的）；"
     "<b>L3 不做，L2 只是人工守门</b>——你不知道谁在往外放人，也没法把每条入群归属到邀请人。"),
    ("img", {"path": "figures/fig1_flow_compare.png",
             "caption": "图 3-1 旧世界 vs 新世界：断旧 → 设闸 → 水印 → 画像【模型】"}),
    ("h2", "3.1 L1 断旧（一次性动作）"),
    ("li", [
        "<b>撤销所有公开过的邀请链接</b>：群设置 → 邀请链接 → 逐条撤销（客户端操作；机器人不能撤销别人创建的链接）。",
        "<b>处理公开 @username</b>：转私有群（推荐，最彻底）；或保留公开但打开全局「Approve new members / 新成员需管理员批准」。",
        "<b>关闭普通成员的「邀请用户」权限</b>：否则群员自己就能创建链接，绕过专属链接水印。",
        "<b>机器人设为管理员</b>，只给必需权限（表 2-3）。",
    ]),
    ("h2", "3.2 L2 设闸（每一步入群都过审批）"),
    ("li", [
        "所有入群都走管理员审批：群全局审批 + 专属链接创建时 <span class=\"mono\">creates_join_request=True</span>。",
        "申请到达 → 机器人解析来源 + 画像评分 → 推送到 ADMIN_CHAT_ID 的卡片（✅ 批准 / ❌ 拒绝 / 🔎 详情）。",
        "高分自动拒绝（默认 ≥80）；黑名单、机器人账号恒拒绝；其余人工一键处理。",
        "管理员在客户端手动点的同意/拒绝也会通过对账保持一致（见 2.3 坑 3）。",
    ]),
    ("h2", "3.3 L3 水印（每人一条专属链接）"),
    ("li", [
        "成员私聊机器人 <span class=\"mono\">/mylink</span> → 每人一条 <span class=\"mono\">u&lt;user_id&gt;</span> 专属链接（同样需审批）。",
        "谁从哪条链接进来 → 在审批卡片和数据库里归属到持有人。",
        "<span class=\"mono\">/links</span> 看每条链接的「申请 / 入群 / 可疑」计数；<span class=\"mono\">/revoke &lt;持有人ID&gt;</span> 单独撤销。",
        "群员不能自己创建链接（L1 已关权限）；链接只在私聊发放，不进群公告贴出。",
    ]),
    ("h2", "3.4 L4 画像（只做线索）"),
    ("li", [
        "0–100 可疑度 = ID 号段 + 资料完整度 + Bio 引流词 + 来源 + 历史行为 + 封禁 Bio 比对。",
        "每个加分项都作为理由显示在卡片上；<span class=\"mono\">/whois</span> 看完整档案（申请史、事件、名下链接）。",
        "只用于排序和提示，不作为“定罪”依据（第七章）。",
    ]),
    ("h2", "3.5 公开群的两条路径"),
    ("table", {
        "header": ["维度", "方案 A：转私有（推荐）", "方案 B：保留公开 @username"],
        "widths": [0.20, 0.40, 0.40],
        "rows": [
            ["外部可搜", "否（t.me/群名 失效）", "是（保留公域流量入口）"],
            ["入群来源可溯", "专属链接 → 持有人", "仅专属链接可溯；@username 无来源链接"],
            ["旧链接处置", "全部撤销", "全部撤销 + 打开全局审批"],
            ["主要剩余风险", "专属链接被转发 → 可定位到持有人", "公开入口持续申请 → 审批洪峰 + 只能靠画像"],
            ["持续工作量", "低", "高（每个公开入口来的都要审）"],
            ["适合", "熟人/半熟人、要控制成员质量", "需要公域引流、能承受审批量"],
        ],
        "caption": "表 3-1 公开群入口的两种处置路径【模型】",
    }),

    # ============================================================ 第四章
    ("h1", "第四章 断旧与设闸：上线操作"),
    ("small", "完整逐步版见 docs/操作清单.md；本章保留顺序表与常见坑，方便对照。"),
    ("h2", "4.1 上线顺序"),
    ("nl", [
        "群设置 → 邀请链接：逐条撤销旧链接（含旧主链接）；拿不准的截图后按旧的算，全部撤销。",
        "处理 @username：转私有（推荐）或打开全局「Approve new members」。",
        "群权限 → 关闭普通成员的「邀请用户」；把机器人设为管理员（邀请用户 / 删除消息 / 封禁用户 / 管理群聊）。",
        "@BotFather /newbot → token 写进 <span class=\"mono\">.env</span>；启动一次 <span class=\"mono\">python -m spyguard</span>。",
        "群里发 <span class=\"mono\">/id@机器人名</span> 拿群 chat_id → 填 GUARD_CHAT_ID；私聊发 <span class=\"mono\">/id</span> 拿 user_id → 填 ADMIN_CHAT_ID；重启。",
        "私聊 <span class=\"mono\">/mylink</span> 拿自己的专属链接；用一个小号走一遍申请 → 审批卡片应显示「来源：个人专属链接 → 持有人 @你」。",
        "群里发公告：旧链接作废；邀请朋友走本人专属链接（模板见附录 A）。",
        "（可选）<span class=\"mono\">QUARANTINE_ENABLED=true</span>：新成员入群先禁言，点按钮验证后才可发言。",
    ]),
    ("h2", "4.2 常见坑"),
    ("table", {
        "header": ["症状", "原因", "处理"],
        "widths": [0.24, 0.44, 0.32],
        "rows": [
            ["收不到入群申请", "没开全局审批 / 链接没开 Request admin approval / 机器人缺 can_invite_users / 已被其他管理员处理",
             "按 4.1 第 2、3 步核对"],
            ["卡片来源显示「无来源链接」", "用户走 @username / 无链接直接申请", "协议限制；转私有或接受"],
            ["卡片来源是「非个人链接」", "链接不是本机器人创建的（新主链接、旧链接、其他管理员链接）", "正常；只有专属链接才归属"],
            ["/mylink 在群里没反应", "默认隐私模式下群里要 @机器人 或回复；且链接只在私聊发", "私聊机器人发 /mylink"],
            ["创建专属链接失败", "机器人不是管理员 / 缺「邀请用户」权限", "重设管理员权限"],
            ["/revoke 失败", "链接不是机器人创建的", "旧链接在客户端撤销"],
            ["点批准提示「Telegram 返回错误」", "申请已在客户端被处理 / 过期", "系统已标记 handled_outside，无需再点"],
        ],
        "caption": "表 4-1 上线高频问题【模型】",
    }),

    # ============================================================ 第五章
    ("h1", "第五章 溯源机器人设计"),
    ("h2", "5.1 结构与原则"),
    ("p",
     "代码分四层：<b>handlers</b>（Telegram 更新路由）→ <b>service</b>（业务核心，只依赖“像 Bot 一样”的对象，"
     "测试与演示可注入 FakeBot）→ <b>db</b>（SQLite）+ <b>formatting</b>（纯文本卡片）+ <b>scoring</b>（纯函数）。"
     "核心业务与网络解耦，所以离线 demo 和 52 个测试不需要 token 就能跑。"),
    ("table", {
        "header": ["模块", "职责", "备注"],
        "widths": [0.27, 0.48, 0.25],
        "rows": [
            ["spyguard/config.py", ".env / 环境变量解析；优先级：显式 env &gt; 进程环境 &gt; .env", "无第三方依赖"],
            ["spyguard/scoring.py", "可疑度纯函数 + ID 号段表", "可单测"],
            ["spyguard/db.py", "6 张表、查询、CSV 导出 zip（utf-8-sig）", "单连接 SQLite"],
            ["spyguard/service.py", "入群申请、成员变动、审批、专属链接、黑名单、quarantine", "核心业务"],
            ["spyguard/formatting.py", "纯文本卡片 + 内联键盘", "不开 parse_mode，防注入"],
            ["spyguard/handlers.py", "16 个命令 + 回调 + 2 个事件处理器", "python-telegram-bot 22.8"],
            ["spyguard/app.py", "Application 组装、post_init / post_shutdown、长轮询", "显式限定 allowed_updates"],
            ["spyguard/fakebot.py · demo.py", "离线 FakeBot 与完整演示", "python -m spyguard.demo"],
        ],
        "caption": "表 5-1 模块结构与职责【模型】",
    }),
    ("h2", "5.2 数据模型（六张表）"),
    ("table", {
        "header": ["表", "关键字段", "用途"],
        "widths": [0.16, 0.58, 0.26],
        "rows": [
            ["users", "user_id PK, username, first_name, bio, has_photo, id_window, score, reasons, status, first_seen / last_seen",
             "用户档案（/whois）"],
            ["join_requests", "id, chat_id, user_id, date, bio, source, link_name / link_url, link_owner_id, score, reasons, status, decided_by / decided_at, notify_message_id",
             "每笔申请 + 审批状态机"],
            ["events", "id, chat_id, user_id, date, kind(join/leave/banned/unbanned), source, link_*, via_join_request, actor_id, score",
             "成员事件时间线"],
            ["invite_links", "chat_id, link, name, owner_user_id, creator_id, creates_join_request, revoked_at, join_requests / joins / suspicious",
             "水印链接与滥用统计"],
            ["blacklist", "user_id PK, reason, added_at, added_by", "黑名单；Bio 比对也用它"],
            ["quarantines", "chat_id + user_id PK, since, until, message_id", "新成员验证状态"],
        ],
        "caption": "表 5-2 SQLite 六张表【模型】",
    }),
    ("h2", "5.3 一次入群申请的完整事件流"),
    ("nl", [
        "新人点链接（专属 / 旧 / 无）→ Bot 收到 <span class=\"mono\">chat_join_request</span>。",
        "<b>解析来源</b>：有 invite_link？→ 先按 URL 查 invite_links；再按 name 正则 <span class=\"mono\">u(\\d+)</span> 匹配持有人当前有效链接；"
        "命中 → personal_link + 持有人；否则 legacy_link；没有链接 → public_username。",
        "<b>画像</b>：头像有无（getUserProfilePhotos，失败按“未知”不扣分）、Bio 引流词、与黑名单 Bio 比对、"
        "历史被拒/退群次数、ID 号段窗口 → score_applicant → 0–100 + 逐项理由。",
        "<b>入库</b>：写 users 与 join_requests（pending）；专属链接累计「申请 / 可疑」计数。",
        "<b>自动拒绝</b>：is_bot / 黑名单 / 分数 ≥ AUTO_DECLINE_SCORE → declineChatJoinRequest，状态 auto_declined；"
        "仍发一张无按钮卡片告知管理员。",
        "<b>推送卡片</b>到 ADMIN_CHAT_ID：来源、持有人、Bio、风险项、可疑度、三按钮（✅ 批准 / ❌ 拒绝 / 🔎 详情）。",
        "<b>管理员点击</b> → approveChatJoinRequest / declineChatJoinRequest → approved / declined → 原卡片编辑为结果；"
        "若 Telegram 报错（已在客户端处理）→ handled_outside。",
        "<b>真正入群</b> → chat_member(join)：若有 pending 申请则对账并继承来源；写 events；"
        "专属链接累计「入群」；向 LOG_CHAT_ID（或 ADMIN_CHAT_ID）发入群记录。",
    ]),
    ("h2", "5.4 审批状态机"),
    ("table", {
        "header": ["状态", "进入条件", "出口"],
        "widths": [0.18, 0.50, 0.32],
        "rows": [
            ["pending", "收到 chat_join_request", "见下五行"],
            ["approved", "机器人批准；或客户端批准后收到 join 事件对账", "终态"],
            ["declined", "机器人拒绝；或黑名单连带拒绝", "终态"],
            ["auto_declined", "机器人自动拒绝（is_bot / 黑名单 / 分数 ≥ 阈值）", "终态"],
            ["handled_outside", "approve / decline 调用失败（多半已被管理员在客户端处理）", "终态"],
        ],
        "caption": "表 5-3 join_requests.status 状态机【模型】",
    }),
    ("h2", "5.5 命令表"),
    ("table", {
        "header": ["命令", "权限", "说明"],
        "widths": [0.26, 0.20, 0.54],
        "rows": [
            ["/mylink", "群成员（私聊）", "领取自己的专属链接（校验当前仍是群成员；已存在则复用）"],
            ["/id", "所有人", "查看 chat_id / user_id 与当前配置"],
            ["/pending", "管理员", "待审批列表（按分数排序，带批准 / 拒绝按钮）"],
            ["/approve · /decline &lt;user_id&gt;", "管理员", "批准 / 拒绝；也支持回复某人的消息"],
            ["/whois &lt;user_id&gt;", "管理员", "档案：来源、申请历史、事件、名下链接"],
            ["/recent [n]", "管理员", "最近成员事件（默认 10 条）"],
            ["/links", "管理员", "专属链接与「申请 / 入群 / 可疑」统计"],
            ["/issue &lt;user_id&gt;", "管理员", "给成员生成专属链接（群聊不贴链接，尝试私信）"],
            ["/revoke &lt;user_id&gt;", "管理员", "撤销某人的专属链接"],
            ["/blacklist · /unblacklist", "管理员", "拉黑 + 封禁 / 解除 + 解封"],
            ["/stats · /export", "管理员", "统计 / 导出全部表为 CSV 压缩包"],
        ],
        "caption": "表 5-4 命令一览（/help 可随时查看）【模型】",
    }),
    ("h2", "5.6 权限与消息安全"),
    ("li", [
        "<b>管理员判定</b>：私聊只认 ADMIN_CHAT_ID；群里通过 getChatMember 检查 creator / administrator；"
        "回调按钮同样校验（不信任 callback_data 的值）。",
        "<b>消息防注入</b>：所有卡片用纯文本发送（不设 parse_mode），用户名 / Bio 里的 &lt; &gt; &amp; * 不会破坏消息或伪造链接。",
        "<b>数据最小化</b>：只存 Telegram 公开返回的字段；默认隐私模式下机器人读不到群聊天内容。",
        "<b>密钥</b>：.env 与 data/ 在 .gitignore；token 不进代码、不进数据库、不进日志。",
    ]),
    ("h2", "5.7 可选：新成员验证（quarantine）"),
    ("nl", [
        "chat_member(join) → restrictChatMember 禁言（直到 until；权限只给几乎全 false 的组合）。",
        "群里发验证按钮（callback：verify:&lt;user_id&gt;），只有本人点击有效。",
        "点击 → 恢复<b>群的默认权限</b>（getChat 的 chat.permissions，而不是“全开”）→ 编辑消息为已验证。",
        "超时：后台任务每 20 秒扫一次；过期者 banChatMember(until_date = now+60) 短封移出"
        "（大于 30 秒才不会被当成永久封禁）。",
        "失败降级：机器人缺禁言权限时自动跳过，不影响入群记录。默认关闭，建议先在测试群验证。",
    ]),

    # ============================================================ 第六章
    ("h1", "第六章 水印链接：把“谁带来的”变成可归属"),
    ("img", {"path": "figures/fig3_watermark.png",
             "caption": "图 6-1 专属链接水印的归属链【模型】【演示】"}),
    ("h2", "6.1 规则"),
    ("li", [
        "<b>命名</b>：链接名称 = <span class=\"mono\">u&lt;user_id&gt;</span>（如 u123456789；Bot API 限制 0–32 字符）。"
        "创建参数 <span class=\"mono\">creates_join_request=True</span>，不设过期与人数上限（撤销靠 /revoke）。",
        "<b>归属只认“本机器人签发”</b>：按 URL 精确匹配 invite_links；再按 name 匹配该持有人当前有效链接。"
        "别人手工创建的 u123456789 不会被误认（测试 test_non_personal_link_named_like_u123_is_still_legacy 覆盖）。",
        "<b>一人一条、复用</b>：/mylink 已有有效链接直接返回；撤销后再领会新建一条。",
        "<b>官方限制</b>：机器人只能撤销自己创建的链接；别人创建的链接 URL 打码 «…»，只能算 legacy_link。",
    ]),
    ("h2", "6.2 能抓到什么、抓不到什么"),
    ("table", {
        "header": ["情形", "结果", "证据强度"],
        "widths": [0.38, 0.36, 0.26],
        "rows": [
            ["成员把专属链接转发给别人（正常邀请）", "归属到该成员", "确定（协议字段）"],
            ["骗子用了某成员的链接", "归属到该成员 → 定位到该链接被泄露", "确定（字段）；不能区分“本人”还是“被转发”"],
            ["成员自己开小号走自己的链接", "归属到该成员", "强线索（无法排除“朋友用他链接”）——不是铁证"],
            ["骗子走旧公共链接", "无归属（legacy_link）", "只能靠评分 + 审批；所以必须先断旧"],
            ["骗子走公开 @username", "无来源（public_username）", "只能靠评分 + 审批"],
            ["管理员直接拉人", "标记 added_by_admin", "操作留痕"],
        ],
        "caption": "表 6-1 水印能覆盖与覆盖不到的情形【模型】",
    }),
    ("h2", "6.3 滥用统计与撤销"),
    ("p",
     "/links 给每条专属链接记三个数：申请数、入群数、高分申请数（≥60）。"
     "当某条链接的“可疑计数”异常升高（比如 2 次申请里 1 次高分），就是持有人链接被公开或滥用的信号："
     "先 <span class=\"mono\">/whois &lt;持有人ID&gt;</span> 了解是谁，再 "
     "<span class=\"mono\">/revoke &lt;持有人ID&gt;</span> 撤销，并通知对方重新领取。"),
    ("h2", "6.4 运营细节"),
    ("li", [
        "<b>为什么必须关普通成员的「邀请用户」</b>：成员自己能造链接的话，骗子可以拿到一条“不属于任何人”的链接，绕开水印。",
        "<b>为什么 /mylink 只在私聊发链接</b>：群里贴出来，其他成员可转发、可冒用；私聊里只有本人拿得到（群里发命令时机器人只提示去私聊）。",
        "<b>链接被转发到公开渠道</b>：/revoke 立即失效；已在群里的老成员不受影响，新人必须重新从某人的新链接申请。",
        "<b>管理员自己发链接</b>：管理员在客户端创建的链接不可能是水印（URL 打码、name 不可控），"
        "只应通过 /issue 或让成员 /mylink 领取；旧主链接撤销后自动生成的新主链接不要再发出去。",
    ]),

    # ============================================================ 第七章
    ("h1", "第七章 可疑度评分模型"),
    ("small", "证据分级：「用户 ID 号段 → 注册窗口」来自公开资料检索【检索】；权重、阈值与组合方式是本文模型【模型】。"),
    ("h2", "7.1 设计原则"),
    ("li", [
        "<b>只做“线索排序”，不做“判决”</b>：分数帮管理员在卡片上快速分辨优先级，最终由人决定。",
        "<b>可解释</b>：每个加分项都原样展示在卡片上，管理员看得到“为什么是 63 分”。",
        "<b>宁可漏报不冤枉</b>：资料类信号（无用户名、无头像）只给低权重；只有黑名单 / 机器人直接 100。",
    ]),
    ("h2", "7.2 权重表"),
    ("img", {"path": "figures/fig4_scoring.png",
             "caption": "图 7-1 可疑度权重与阈值（等级线：30 中 / 60 高 / 80 默认自动拒绝）【模型】"}),
    ("table", {
        "header": ["信号", "分值", "说明"],
        "widths": [0.32, 0.18, 0.50],
        "rows": [
            ["黑名单 / 账号是机器人", "+100", "直接到顶，自动拒绝"],
            ["Bio 与已封禁账号相同", "+25", "小号复用同一段引流简介"],
            ["ID ≥ 8.6B（预估 2026-03 后注册）", "+15", "不足 1 年（表 7-2）"],
            ["ID 8.5–8.6B", "+10", "2025-11 至 2026-02"],
            ["ID 8.2–8.5B", "+5", "2025-08 至 2025-11"],
            ["ID 8.0–8.2B", "+2", "2024-09 至 2025-07；低于 8.0B 记 0（老号）"],
            ["没有用户名 / 没有头像", "+8 / +10", "头像获取失败按“未知”，不加分"],
            ["Bio 含链接或引流词", "+15", "t.me/、http、www、广告、推广、引流、兼职、返利、加群、博彩、USDT 等"],
            ["经非个人链接", "+15", "旧公共链接 / 他人创建的链接"],
            ["无来源链接", "+10", "公开 @username / 直接申请"],
            ["曾被拒绝：每次", "+15（上限 30）", "反复申请者"],
            ["历史进退群：每次", "+8（上限 16）", "反复进退者"],
            ["管理员拉入", "0", "来源 added_by_admin 不加风险"],
        ],
        "caption": "表 7-1 可疑度评分规则（总分封顶 100；≥30 中，≥60 高，≥80 默认自动拒绝）【模型】",
    }),
    ("h2", "7.3 用户 ID 号段 → 注册窗口"),
    ("img", {"path": "figures/fig5_id_age.png",
             "caption": "图 7-2 用户 ID 号段与预估注册窗口（2026-12 基准）【检索】"}),
    ("table", {
        "header": ["ID 号段", "预估注册窗口", "风险分", "来源"],
        "widths": [0.20, 0.34, 0.14, 0.32],
        "rows": [
            ["≥ 8.6B", "2026-03 之后", "+15", "tg_account_age v3.20 / 检索"],
            ["8.5–8.6B", "2025-11 → 2026-02", "+10", "同上"],
            ["8.2–8.5B", "2025-08 → 2025-11", "+5", "同上"],
            ["8.0–8.2B", "2024-09 → 2025-07", "+2", "同上"],
            ["&lt; 8.0B", "2024-09 之前", "0", "视为老号"],
        ],
        "caption": "表 7-2 用户 ID 号段与预估注册窗口【检索】",
    }),
    ("small",
     "误差与边界：ID 分配不严格按时间（靓号、拍卖号会跳号）。公开拟合的中位误差约 1.2 个月、"
     "90 分位约 3.8 个月；2025–2026 段最缺乏独立验证（有样本被估算高 3 个月，甚至给出不可能的日期）。"
     "所以它只配 +15 的辅助分，永远不能单独定案。"),
    ("h2", "7.4 四个演示样例（离线 FakeBot）"),
    ("table", {
        "header": ["样例", "资料", "来源", "分数拆解", "结果"],
        "widths": [0.15, 0.27, 0.14, 0.27, 0.17],
        "rows": [
            ["Alice（老群员）", "有用户名、有头像、ID 1.23 亿", "旧公共链接",
             "+15（旧链接）", "15 低 → 批准"],
            ["骗子 B", "无用户名、无头像、Bio「加群领福利 t.me/…」、ID 8.71B", "旧公共链接",
             "+15 ID +8 +10 +15 Bio +15 旧链 = 63", "63 高 → 拒绝"],
            ["Dave（Carol 的朋友）", "有用户名、有头像、ID 8.70B", "Carol 专属链接 u234567890",
             "+15（ID）", "15 低 → 批准，归属 Carol"],
            ["骗子 E", "无用户名、无头像、Bio 引流、ID 8.80B", "Carol 专属链接 u234567890",
             "+15 ID +8 +10 +15 Bio = 48", "48 中 → 拒绝；定位到 Carol 的链接"],
        ],
        "caption": "表 7-3 离线 demo 的四个样例（python -m spyguard.demo 的实际输出）【演示】",
    }),
    ("small",
     "注意：骗子 E 的 48 分没有达到 ≥60 的“高分”门槛，所以 /links 里的「可疑」计数仍是 0——"
     "这正是为什么 /links 的计数只是辅助信号：管理员应同时看每条链接的申请明细（/whois 持有人），"
     "发现异常就 /revoke。演示数据不代表真实群。"),
    ("h2", "7.5 误报、漏报与对抗"),
    ("li", [
        "<b>能被评分拦住的</b>：新注册小号 + 资料空白 + 引流 Bio + 旧链接/无来源；反复被拒 / 反复进退群；与封禁号同 Bio。",
        "<b>拦不住的</b>：养了很久的老号、买来的号、盗来的号、真人手动操作——他们拿得到低分。"
        "所以评分只能辅助，主防线仍是审批 + 水印。",
        "<b>可能误报</b>：刚注册的正常新用户、不用头像的老用户会被给到 10–40 分，仍在“中 / 低”区间，"
        "默认不会自动拒绝（自动线 80）。管理员在卡片上能看到逐项理由再决定。",
    ]),

    # ============================================================ 第八章
    ("h1", "第八章 部署与运维"),
    ("h2", "8.1 部署形态"),
    ("table", {
        "header": ["方式", "命令 / 位置", "适用"],
        "widths": [0.20, 0.52, 0.28],
        "rows": [
            ["本地 Python", "pip install -r requirements.txt → python -m spyguard", "先用起来；电脑常开"],
            ["Docker", "docker compose up -d --build（数据卷 ./data）", "服务器长期运行"],
            ["systemd / 任务计划", "模板在 docs/部署与运维.md §4", "开机自启"],
        ],
        "caption": "表 8-1 三种部署方式【模型】",
    }),
    ("h2", "8.2 配置项（.env）"),
    ("table", {
        "header": ["变量", "默认", "作用"],
        "widths": [0.32, 0.20, 0.48],
        "rows": [
            ["BOT_TOKEN", "—（必填）", "@BotFather 的 token；只写 .env，不要发到聊天里"],
            ["GUARD_CHAT_ID", "—（强烈建议，数字 ID）", "受保护群；/mylink、封禁、专属链接都用它"],
            ["ADMIN_CHAT_ID", "—（强烈建议）", "你的私聊数字 ID：审批卡片、入群记录、报错发到这里"],
            ["LOG_CHAT_ID", "空", "填了则入群记录发到日志频道/群，替代 ADMIN_CHAT_ID"],
            ["DB_PATH", "data/spyguard.db", "SQLite 文件路径"],
            ["AUTO_DECLINE_SCORE", "80", "≥ 该分数自动拒绝；101 = 关闭自动拒绝"],
            ["PERSONAL_LINK_REQUIRE_APPROVAL", "true", "个人专属链接是否也要管理员审批"],
            ["QUARANTINE_ENABLED / QUARANTINE_MINUTES", "false / 10", "新成员禁言 + 按钮验证（可选）"],
            ["TZ_OFFSET", "8", "消息里时间显示的小时偏移（默认 UTC+8）"],
        ],
        "caption": "表 8-2 环境变量【模型】",
    }),
    ("h2", "8.3 端到端验收（需要你的 token）"),
    ("p",
     "完整 8 步见 docs/部署与运维.md §7，摘要：① 按操作清单处理群设置；② 机器人设为管理员并给权限；"
     "③ 私聊 /start、/id；④ 群里发 /id@机器人 拿群 ID 填 GUARD_CHAT_ID 并重启；"
     "⑤ 私聊 /mylink → 小号走链接申请 → 审批卡片显示持有人 → 批准；"
     "⑥ 用可疑号走旧链接 → 应出现高分卡片且自动拒绝；⑦ /pending 列表与按钮；"
     "⑧ 在测试群试 /blacklist 与 /unblacklist。"),
    ("p",
     "<b>已经在本机离线验证的部分</b>：52 个 pytest 用例通过（明细见附录 C）；"
     "<span class=\"mono\">python -m spyguard.demo</span> 完整跑通（表 7-3）；"
     "<span class=\"mono\">build_application</span> 在无网络下完成装配（19 个处理器、allowed_updates 限定）。"
     "<b>尚未验证的部分</b>：真实 api.telegram.org 的网络调用需要你的 Bot token 才能跑——报告不虚构该结果。"),
    ("h2", "8.4 日常运维速查"),
    ("table", {
        "header": ["场景", "操作"],
        "widths": [0.34, 0.66],
        "rows": [
            ["收到审批卡片", "看「来源 + 可疑度」→ ✅ 批准 / ❌ 拒绝，或 🔎 详情"],
            ["骗子从某专属链接进来", "/revoke &lt;持有人ID&gt; 撤销链接；/whois &lt;持有人ID&gt; 看是谁；必要时 /blacklist &lt;骗子ID&gt;"],
            ["骗子已在群里发广告", "回复他的消息发 /blacklist [原因] → 拉黑 + 封禁 + 删消息"],
            ["排查可疑用户", "/whois &lt;user_id&gt;；/recent 20"],
            ["找泄漏源", "/links：看「可疑」计数与「申请」量的异常，找持有人核实"],
            ["备份", "私聊 /export 下载 zip；或停服后复制 data/spyguard.db"],
        ],
        "caption": "表 8-3 日常运维速查【模型】",
    }),
    ("h2", "8.5 排错（高频）"),
    ("table", {
        "header": ["症状", "处理"],
        "widths": [0.32, 0.68],
        "rows": [
            ["收不到入群申请", "核对全局审批 / 链接审批开关 / can_invite_users / 是否已被其他管理员处理"],
            ["来源显示「无来源链接」", "走 @username 或直申；协议没有 invite_link"],
            ["来源显示「非个人链接」", "链接不是本 Bot 签发的（主链接、旧链接）"],
            ["/mylink 在群里没反应", "群里需 @机器人 或回复消息；链接只在私聊发放"],
            ["/revoke 失败", "链接不是 Bot 创建的"],
            ["日志一直重连", "服务器连不上 api.telegram.org，需要自备代理（项目不内置）"],
        ],
        "caption": "表 8-4 高频排错【模型】",
    }),

    # ============================================================ 第九章
    ("h1", "第九章 局限、边界与合规"),
    ("h2", "9.1 做不到的事（一张表）"),
    ("table", {
        "header": ["想做的事", "结论", "原因"],
        "widths": [0.32, 0.18, 0.50],
        "rows": [
            ["查旧公共链接是谁分享的", "❌ 做不到", "无记名令牌，无分享链日志"],
            ["证明新号属于某群员", "❌（只能给线索）", "无手机号 / 设备 / IP；ID 号段仅估算"],
            ["让公开 @username 带来源链接", "❌ 做不到", "协议没有 invite_link"],
            ["撤销别人创建的链接", "❌ 做不到", "Bot API 只允许撤销 Bot 创建的链接"],
            ["从机器人侧打开全局审批", "❌ 做不到", "无 Bot API，只能在客户端设置"],
            ["区分「本人转发」与「别人转发了他的链接」", "❌ 做不到", "都归属到同一持有人；可撤销、需核实"],
        ],
        "caption": "表 9-1 能力边界（别再花时间）【文档】【模型】",
    }),
    ("h2", "9.2 证据分级回顾"),
    ("li", [
        "【文档】字段、权限与限制来自 core.telegram.org/bots/api（2026-12-25 抓取，Bot API 10.x）。"
        "官方文档持续更新，升级时以最新页面为准。",
        "【检索】ID 号段 → 注册窗口来自公开拟合与实测样本（tg_account_age v3.20 等，2026 年）；"
        "2025–2026 区间最不稳健。",
        "【模型】评分权重、阈值、四层防线、事件流与数据模型是本文方案，不是 Telegram 的官方能力。",
        "【演示】离线 demo 的卡片与分数由 FakeBot 生成；真实群里的行为可能不同。",
    ]),
    ("h2", "9.3 隐私与合规"),
    ("li", [
        "机器人只存 Telegram 公开返回的字段：用户 ID、用户名、姓名、语言、是否 Premium、是否机器人、Bio、有无头像、来源链接、时间；"
        "不存群聊天内容（默认隐私模式下也读不到）。",
        "数据只存在你自管的 SQLite；/export 只对管理员开放；token 与数据库都不进 git。",
        "建议在群公告中告知：入群需要审批，群内会记录邀请来源。涉及他人数据处理时遵守所在地法律"
        "（如个人信息保护相关要求）；评分只是线索，不要仅凭分数公开指控成员。",
    ]),
    ("h2", "9.4 路线图（v0.2 候选）"),
    ("li", [
        "guard bot 能力：query_id + answerChatJoinRequestQuery（10 秒内自动裁决）；"
        "sendChatJoinRequestWebApp 做真人验证 / 答题。",
        "行为关联：新号入群后短时间内与某成员互动 / 内容相似度（仅线索，注明误报）。",
        "多群支持与管理面板；SQLite WAL 与迁移脚本；Webhook 模式。",
        "成员自助页：查看“我邀请过的人”；被撤销链接的自动通知；管理员二审。",
    ]),

    # ============================================================ 附录 A
    ("h1", "附录 A 命令速查与群公告模板"),
    ("h2", "A.1 成员命令（私聊机器人）"),
    ("code", "/start      # 查看说明\n/mylink     # 领取你的个人专属邀请链接（每人唯一）\n/id         # 查看自己的 user_id"),
    ("h2", "A.2 管理员命令（私聊机器人或 ADMIN_CHAT_ID）"),
    ("code",
     "/pending                    # 待审批入群申请（带按钮）\n"
     "/whois 123456789            # 用户档案：来源、申请史、事件、名下链接\n"
     "/links                      # 专属链接统计（找泄漏源）\n"
     "/revoke 123456789           # 撤销某人的专属链接\n"
     "/issue 123456789            # 给成员生成专属链接（尝试私信对方）\n"
     "/blacklist 123456789 发广告  # 拉黑 + 封禁（也可回复其消息发送）\n"
     "/unblacklist 123456789      # 解除\n"
     "/recent 20                  # 最近成员事件\n"
     "/stats                      # 统计总览\n"
     "/export                     # 导出 CSV 压缩包"),
    ("h2", "A.3 群公告模板（可直接复制）"),
    ("quote",
     "【入群方式调整公告】<br>"
     "各位群友：<br>"
     "1. 之前公开过的群链接全部作废，请勿再使用或转发。<br>"
     "2. 想邀请朋友进群：请私聊 @你的机器人 发送 /mylink，领取「你自己的专属邀请链接」，把这条链接发给朋友即可。<br>"
     "3. 新人进群需要管理员批准，请耐心等待。<br>"
     "4. 不要把自己的专属链接贴到公开地方；链接被滥用会被单独撤销。<br>"
     "5. 群内禁止广告；违规者会被拉黑并移出。"),
    ("h2", "A.4 可疑度速查"),
    ("card", {"compact": True, "title": "分数怎么读", "lines": [
        "0–29 低：正常放行；30–59 中：看一眼来源与 Bio 再决定；60–100 高：默认重点怀疑（≥80 自动拒绝）。",
        "100 分 = 黑名单或机器人账号（自动拒绝；黑名单会连带拒绝）——不要试图手动批准。",
        "所有分数都只是线索：老号、买号、盗号可以拿低分；新注册的正常用户可能拿 10–40 分。",
    ]}),

    # ============================================================ 附录 B 代码
    ("h1", "附录 B 代码清单"),
    ("small",
     "以下按文件名列出 spyguard/ 全部源码（构建时直接读取源文件生成，与仓库一致）。"
     "测试（tests/）、报告构建脚本（build.py / build_html.py / charts.py / content.py）与文档见仓库。"),
]

_CODE_FILES = [
    "__init__.py", "config.py", "scoring.py", "db.py", "formatting.py",
    "service.py", "handlers.py", "app.py", "__main__.py", "fakebot.py", "demo.py",
]

for _name in _CODE_FILES:
    _path = os.path.join(ROOT, "spyguard", _name)
    with open(_path, "r", encoding="utf-8") as _f:
        _src = _f.read()
    _lines = _src.count("\n") + 1
    BLOCKS.append(("h3", f"spyguard/{_name}（{_lines} 行）"))
    BLOCKS.append(("code", _src))

BLOCKS += [
    # ============================================================ 附录 C
    ("h1", "附录 C 测试清单"),
    ("p",
     "运行 <span class=\"mono\">python -m pytest -q</span> → <b>52 passed</b>。"
     "测试不依赖网络与真实 token：使用 FakeBot + 内存 SQLite + python-telegram-bot 的模型对象。"),
    ("table", {
        "header": ["测试文件", "用例数", "覆盖内容"],
        "widths": [0.24, 0.10, 0.66],
        "rows": [
            ["tests/test_scoring.py", "10",
             "ID 窗口边界、权重叠加与 100 封顶、等级阈值、引流正则、source 权重、按未知头像处理、Bio 与封禁匹配加分"],
            ["tests/test_db.py", "7",
             "user upsert、申请生命周期与 pending 排序、对账、事件/退群计数、链接统计与撤销恢复、黑名单与 Bio 匹配、quarantine、stats 与 zip 导出（BOM）"],
            ["tests/test_service.py", "24",
             "入群申请来源归属、审批卡片与按钮回调数据、自动拒绝、公开用户名、历史行为评分、Bio 与封禁比对、"
             "审批状态机与 API 失败降级、chat_member 对账与来源继承、管理员拉人、退群/封禁/解封、"
             "quarantine 验证与超时移出、专属链接创建/复用/撤销/防冒充、打码链接、黑名单、whois/stats/export"],
            ["tests/test_formatting.py", "8",
             "时间时区、用户/来源显示、卡片与档案文本、键盘回调数据"],
            ["tests/test_app_wiring.py", "3",
             ".env 优先级、缺 token 报错、Application 装配（19 个处理器、allowed_updates 集合）"],
        ],
        "caption": "表 C-1 测试文件与覆盖范围【演示→已验证】",
    }),
    ("small",
     "注：chat_join_request / chat_member 的字段解析用的是 python-telegram-bot 的模型对象（按 Bot API 文档字段构造）；"
     "真实 Telegram 端到端仍需 token 验证（见 8.3）。"),

    # ============================================================ 附录 D
    ("h1", "附录 D 来源与说明"),
    ("table", {
        "header": ["编号", "来源", "用途", "访问日期"],
        "widths": [0.09, 0.43, 0.34, 0.14],
        "rows": [
            ["[1]", "Telegram Bot API 官方文档：core.telegram.org/bots/api",
             "ChatJoinRequest / ChatMemberUpdated / ChatInviteLink / createChatInviteLink / "
             "revokeChatInviteLink / approveChatJoinRequest / ChatFullInfo.guard_bot / "
             "answerChatJoinRequestQuery 的字段、权限与限制", "2026-12-25 抓取"],
            ["[2]", "github.com/sepiol026-wq/telegram-id-age-research",
             "用户 ID 号段 → 注册时间拟合与误差统计（中位约 1.2 个月）", "2026-12-25 检索"],
            ["[3]", "tg_account_age v3.20 等公开实现",
             "8.0B–8.6B+ ID 区间的注册窗口", "2026-12-25 检索"],
            ["[4]", "Bot API 变更记录（10.1：guard bot / query_id / answerChatJoinRequestQuery）",
             "2.5 节新近能力记录", "2026-12-25 检索"],
            ["[5]", "github.com/white-white-bear/tg-spy-guard",
             "本项目的代码、操作清单、部署文档与报告", "2026-12-25"],
        ],
        "caption": "表 D-1 引用来源",
    }),
    ("small",
     "说明：搜索摘要属于二次转述；本报告对字段、权限与限制以 [1] 官方文档为准，对 ID 号段以 [2][3] 的拟合为准并保留误差声明。"
     "Bot API 文档持续更新（抓取版本 10.x，含 2026 年新增字段），部署前建议再次核对官方页面。"),
    ("spacer", {"h": 16}),
    ("small", "报告完。v0.1 ｜ 2026-12-25 ｜ 代码与文档：github.com/white-white-bear/tg-spy-guard"),
]
