# tg-spy-guard

Telegram **公开群**防骗子 / 抓卧底的溯源审批机器人（v0.1）。

解决的问题：群链接公开过之后，骗子有组织地通过旧公共链接进来发广告；想追踪是谁把链接漏出去的。

## 先看结论（能做什么 / 不能做什么）

| 想法 | 能否实现 | 说明 |
|---|---|---|
| 追踪「谁把公开链接分享出去了」 | ❌ 做不到 | 邀请链接是无记名令牌，Telegram 不记录分享链 |
| 追踪「每个新进来的人用了哪条链接」 | ✅ 做得到 | 机器人作为管理员接收 `chat_join_request` / `chat_member`，里面有 `invite_link` |
| 用「一人一条专属链接」抓泄密者 / 小号 | ✅ 做得到（只对新链接有效） | 每人一条 `u<用户ID>` 专属链接；谁走哪条链接进来一目了然 |
| 证明「某个新号 = 某个老群员的小号」 | ❌ 只能给线索 | Telegram 不暴露手机号/设备/IP；只能靠 ID 号段 + 资料画像打分 |

**根治思路**：断旧（撤销旧链接 / 处理公开 `@username` 入口）→ 设闸（全局入群审批）→ 水印（个人专属链接）→ 画像（可疑度评分）。

## 功能

- **入群审批**：`chat_join_request` 推送审批卡片到管理员私聊，内联按钮一键批准/拒绝；`/pending` 列表；`/approve` `/decline`
- **来源溯源**：每条申请/入群记录来源链接（个人专属链接 → 持有人；旧公共链接；无来源链接/公开用户名）
- **个人专属链接水印**：成员私聊机器人 `/mylink` 领取唯一链接（`name=u<user_id>`）；`/links` 看每条链接的申请/入群/可疑统计；`/revoke` 单独撤销
- **可疑度评分 0–100**：ID 号段估注册窗口、无用户名/头像、Bio 引流词、曾拒绝/进退群、来源不是专属链接、Bio 与已封禁账号相同、黑名单/机器人等；高分自动拒绝（默认 ≥80）
- **用户档案**：`/whois <user_id>` 历史申请、事件、名下链接
- **黑名单**：`/blacklist` 一键封禁；`/unblacklist`
- **可选新成员验证**：`QUARANTINE_ENABLED=true` → 新成员先禁言，点按钮验证后才可发言，超时移出
- **导出**：`/export` 把全部表导出为 CSV 压缩包（utf-8-sig，Excel 直开）

## 快速开始

```powershell
# 1. 建机器人：Telegram 找 @BotFather → /newbot → 拿 token
# 2. 装依赖
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. 先离线跑一遍演示（不需要 token）
python -m spyguard.demo

# 4. 配置
Copy-Item .env.example .env
# 编辑 .env：BOT_TOKEN / GUARD_CHAT_ID / ADMIN_CHAT_ID

# 5. 启动
python -m spyguard
```

**第一次上线请按 [`docs/操作清单.md`](docs/操作清单.md) 逐条做**——尤其是公开群的两个入口（旧邀请链接 + `@username`）必须先处理，否则机器人装好了骗子照样进。

部署到服务器 / Docker / 开机自启见 [`docs/部署与运维.md`](docs/部署与运维.md)。

## 命令

| 命令 | 谁用 | 作用 |
|---|---|---|
| `/mylink` | 群成员（私聊） | 领取个人专属邀请链接 |
| `/id` | 所有人 | 查看 chat_id / user_id |
| `/pending` | 管理员 | 待审批申请（带按钮） |
| `/approve` `/decline` `<user_id>` | 管理员 | 批准 / 拒绝（也可回复消息） |
| `/whois <user_id>` | 管理员 | 用户档案与来源 |
| `/recent [n]` | 管理员 | 最近入群/退群/封禁事件 |
| `/links` | 管理员 | 专属链接与使用统计 |
| `/issue <user_id>` | 管理员 | 给成员生成专属链接（群聊会尝试私信，不贴链接） |
| `/revoke <user_id>` | 管理员 | 撤销某人的专属链接 |
| `/blacklist <user_id> [原因]` | 管理员 | 加黑名单 + 封禁 |
| `/unblacklist <user_id>` | 管理员 | 解除 |
| `/stats` | 管理员 | 统计 |
| `/export` | 管理员 | 导出 CSV 压缩包 |
| `/help` | 所有人 | 命令一览 |

## 仓库结构

```
spyguard/            机器人源码
  config.py          环境变量 / .env
  scoring.py         可疑度评分（纯函数）
  db.py              SQLite 存储
  formatting.py      消息卡片与按钮
  service.py         核心业务（不依赖真实 Telegram，可注入 FakeBot）
  handlers.py        PTB 命令 / 回调 / 事件路由
  app.py             组装与启动
  fakebot.py         离线 FakeBot（demo 与测试用）
  demo.py            离线演示：python -m spyguard.demo
tests/               52 个 pytest 用例
docs/操作清单.md       上线前必须做的群设置步骤
docs/部署与运维.md     部署、配置项、排错、日常 SOP
build.py / build_html.py / charts.py / content.py / sections/
                     PDF 报告构建（A4；out/ 为成品）
out/                  PDF 报告
```

## 测试

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## 报告

`out/Telegram群防骗子与溯源方案_v0.1.pdf`（源码在 `sections/`，构建方式见 `docs/部署与运维.md` 末尾）。

## 局限

- 不能追溯已公开旧链接的分享者，也不能证明小号归属——评分只是线索，**证据分级**见报告。
- 公开群保留 `@username` 时，通过用户名直接申请/加入没有来源链接，只能靠审批 + 画像。
- 用户 ID 号段估算注册时间误差约 ±1–4 个月，且 ID 不严格单调；仅作辅助。
- Bot API 无法列出/撤销别人创建的邀请链接——旧链接需要群主在 Telegram 客户端里手动处理。

## License

MIT
