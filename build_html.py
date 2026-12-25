# -*- coding: utf-8 -*-
"""HTML → Chrome 无头打印 → PyMuPDF 页脚

用法：python build.py prepare | finish
输出：out/Telegram群防骗子与溯源方案_v0.1.pdf
"""
import os
import sys
import io
import html

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(HERE, "figures")
OUT_DIR = os.path.join(HERE, "out")
HTML_PATH = os.path.join(HERE, "_doc.html")
PDF_RAW = os.path.join(HERE, "_doc_raw.pdf")
PDF_OUT = os.path.join(OUT_DIR, "Telegram群防骗子与溯源方案_v0.1.pdf")

TITLE = "Telegram 群防骗子与溯源方案"
SUB = "公开群被旧链接反复渗透：可行性边界、四层防线与可部署机器人"
FOOTER = f"{TITLE} · {SUB}"

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

CSS = """
@page { size: A4; margin: 20mm 19mm 26mm 19mm; }
* { box-sizing: border-box; }
body {
  margin: 0; background: #ffffff; color: #333333;
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
  font-size: 10.2pt; line-height: 1.74;
}
p { margin: 0 0 6pt 0; text-align: justify; orphans: 2; widows: 2; }
b { color: #232323; font-weight: 700; }
.mono {
  font-family: Consolas, "Courier New", monospace;
  font-size: 0.93em; color: #1B6E5A;
  overflow-wrap: anywhere;
}
h1 {
  font-size: 17pt; color: #2B4C7E; font-weight: 700; line-height: 1.5;
  margin: 18pt 0 10pt 0; padding-top: 10pt;
  border-top: 1.4pt solid #2B4C7E; break-after: avoid;
}
h2 { font-size: 12.5pt; color: #232323; font-weight: 700; line-height: 1.5;
     margin: 14pt 0 6pt 0; break-after: avoid; }
h3 { font-size: 11pt; color: #2B4C7E; font-weight: 700; line-height: 1.5;
     margin: 12pt 0 5pt 0; break-after: avoid; }
h4 { font-size: 10.2pt; color: #232323; font-weight: 700; line-height: 1.6;
     margin: 10pt 0 3pt 0; break-after: avoid; }
ul, ol { margin: 0 0 8pt 0; padding-left: 18pt; }
li { margin: 0 0 4pt 0; text-align: justify; line-height: 1.74;
     orphans: 2; widows: 2; }
.panel {
  background: #F6F6F3; border-left: 2.6pt solid #7A7A7A;
  padding: 9pt 12pt; margin: 7pt 0 10pt 0; color: #4A4A4A;
  line-height: 1.76; break-inside: avoid;
}
.panel p { margin: 0; }
.callout {
  background: #FAF0EC; border-left: 2.6pt solid #9C3D2E;
  padding: 10pt 13pt; margin: 9pt 0 12pt 0; color: #7E2F23;
  font-weight: 700; line-height: 1.76; break-inside: avoid;
}
.card {
  border: 0.7pt solid #D5D5CE; border-left: 3pt solid #2B4C7E;
  background: #FFFFFF; padding: 9pt 12pt 8pt 12pt;
  margin: 8pt 0 11pt 0; break-inside: avoid;
}
.card-title {
  font-weight: 700; color: #2B4C7E; font-size: 10.6pt;
  margin: 0 0 5pt 0; line-height: 1.5;
}
.card-title.warn { color: #9C3D2E; }
.card .line {
  font-size: 9.7pt; line-height: 1.72; color: #3A3A3A;
  margin: 0 0 3.5pt 0; text-align: justify;
}
.card.compact { padding: 6.5pt 11pt 5pt 11pt; margin: 6pt 0 7pt 0; }
.card.compact .card-title { font-size: 10.2pt; margin-bottom: 3.5pt; }
.card.compact .line { font-size: 9.2pt; line-height: 1.62; margin-bottom: 2pt; }
.card .line b { color: #232323; }
pre.code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 7.4pt; line-height: 1.45; color: #2A4A42;
  background: #F6F6F3; border: 0.6pt solid #DCDCD6;
  border-left: 2.6pt solid #1B6E5A;
  padding: 6pt 8pt; margin: 5pt 0 8pt 0;
  white-space: pre-wrap; word-break: break-all;
}
figure { margin: 8pt 0 0 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 112mm; height: auto; }
figcaption, .caption {
  text-align: center; font-size: 9pt; line-height: 1.55;
  color: #7A7A7A; margin: 5pt 0 12pt 0;
}
.tbl-wrap { break-inside: avoid; margin: 6pt 0 0 0; }
table { width: 100%; border-collapse: collapse; font-size: 8.9pt; line-height: 1.55; }
th { background: #EDEFF3; color: #232323; font-weight: 700; font-size: 9.3pt;
     text-align: left; padding: 4.5pt 5pt;
     border-top: 0.6pt solid #DCDCD6; border-bottom: 0.9pt solid #7A7A7A; }
td { padding: 4.5pt 5pt; border-bottom: 0.4pt solid #DCDCD6; vertical-align: top; }
tr:last-child td { border-bottom: 0.6pt solid #DCDCD6; }
tr { break-inside: avoid; }
.keep { break-inside: avoid; }
.pagebreak { break-before: page; }
.small { font-size: 9pt; color: #7A7A7A; line-height: 1.65; }
.cover { break-after: page; }
.cover-title { font-size: 31pt; line-height: 1.42; color: #2B4C7E; font-weight: 700; }
.cover-sub { font-size: 14.5pt; line-height: 1.78; color: #232323; }
.cover-rule { border-top: 1.8pt solid #2B4C7E; margin: 12pt 0 12pt 0; }
.cover-meta { font-size: 10.2pt; line-height: 1.7; color: #7A7A7A; }
.cover-note {
  background: #F6F6F3; border: 0.6pt solid #DCDCD6;
  border-left: 2.6pt solid #DCDCD6; padding: 10pt 12pt;
  font-size: 9.6pt; line-height: 1.74; color: #7A7A7A;
  break-inside: avoid;
}
"""


def esc(s):
    """内容里允许 <b> / <br> / <span class="mono">，其余按原样输出。"""
    return s


def render_table(block):
    header = block["header"]
    rows = block["rows"]
    widths = block["widths"]
    out = ['<div class="tbl-wrap"><table>']
    out.append("<colgroup>")
    for w in widths:
        out.append(f'<col style="width:{w * 100:.2f}%">')
    out.append("</colgroup><thead><tr>")
    for h in header:
        out.append(f"<th>{esc(h)}</th>")
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>")
        for cell in row:
            out.append(f"<td>{esc(cell) if cell else ''}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    if block.get("caption"):
        out.append(f'<div class="caption">{esc(block["caption"])}</div>')
    else:
        out.append('<div style="height:10pt"></div>')
    out.append("</div>")
    return "".join(out)


def render_card(block):
    cls = "card-title warn" if block.get("warn") else "card-title"
    box = "card compact" if block.get("compact") else "card"
    out = [f'<div class="{box}"><div class="{cls}">{esc(block["title"])}</div>']
    for line in block["lines"]:
        out.append(f'<div class="line">{esc(line)}</div>')
    out.append("</div>")
    return "".join(out)


def render_block(it):
    k, v = it
    if k in ("h1", "h2", "h3", "h4"):
        return f"<{k}>{esc(v)}</{k}>"
    if k == "p":
        return f"<p>{esc(v)}</p>"
    if k == "small":
        return f'<p class="small">{esc(v)}</p>'
    if k == "quote":
        return f'<div class="panel"><p>{esc(v)}</p></div>'
    if k == "callout":
        return f'<div class="callout">{esc(v)}</div>'
    if k == "formula":
        return f'<div class="panel" style="text-align:center"><b>{esc(v)}</b></div>'
    if k == "code":
        return f'<pre class="code">{html.escape(v)}</pre>'
    if k == "li":
        return "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in v) + "</ul>"
    if k == "nl":
        return "<ol>" + "".join(f"<li>{esc(x)}</li>" for x in v) + "</ol>"
    if k == "img":
        cap = v.get("caption")
        c = f"<figcaption>{esc(cap)}</figcaption>" if cap else ""
        return f'<figure><img src="{v["path"]}" alt="">{c}</figure>'
    if k == "table":
        return render_table(v)
    if k == "card":
        return render_card(v)
    if k == "keep":
        return '<div class="keep">' + "".join(render_block(x) for x in v) + "</div>"
    if k == "spacer":
        return f'<div style="height:{v.get("h", 10)}pt"></div>'
    if k == "pagebreak":
        return '<div class="pagebreak"></div>'
    raise ValueError(f"未知内容块：{k}")


def render_cover(items):
    out = ['<section class="cover">']
    for k, v in items:
        if k == "cover_title":
            out.append(f'<div class="cover-title">{esc(v)}</div>')
        elif k == "cover_sub":
            out.append(f'<div class="cover-sub">{esc(v)}</div>')
        elif k == "cover_meta":
            out.append(f'<div class="cover-meta">{esc(v)}</div>')
        elif k == "cover_note":
            out.append(f'<div class="cover-note">{esc(v).replace(chr(10), "<br>")}</div>')
        elif k == "cover_rule":
            out.append('<div class="cover-rule"></div>')
        elif k == "spacer":
            out.append(f'<div style="height:{v.get("h", 10)}pt"></div>')
    out.append("</section>")
    return "".join(out)


def prepare():
    """图 + HTML。Chrome 打印由外层 PowerShell 执行（见 README）。"""
    print("[1/3] 生成图表 ...")
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    import charts
    for name, fn in charts.ALL:
        fn(os.path.join(FIG_DIR, name))
        print(f"      ok {name}")

    print("[2/3] 生成 HTML ...")
    import content
    body = render_cover(content.COVER)
    body += "".join(render_block(x) for x in content.BLOCKS)
    html_doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{TITLE}</title>
<style>{CSS}</style></head>
<body>{body}</body></html>"""
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_doc)
    print(f"      ok {HTML_PATH}")


def finish():
    """给已由 Chrome 打印好的 PDF 补页脚与元数据。"""
    if not os.path.exists(PDF_RAW) or os.path.getsize(PDF_RAW) == 0:
        raise RuntimeError(f"未找到 Chrome 输出：{PDF_RAW}")
    print("[3/3] 添加页脚与元数据 ...")
    doc = fitz.open(PDF_RAW)
    n = doc.page_count
    left, right = 53.9, 595.3 - 53.9
    for i, page in enumerate(doc):
        if i == 0:
            continue
        page.insert_text((left, 799.5), FOOTER, fontname="china-s",
                         fontsize=7.6, color=(0.478, 0.478, 0.478))
        page.draw_line(fitz.Point(left, 790.5), fitz.Point(right, 790.5),
                       color=(0.863, 0.863, 0.831), width=0.5)
        num = str(i + 1)
        w = fitz.get_text_length(num, fontname="helv", fontsize=8)
        page.insert_text((right - w, 799.5), num, fontname="helv",
                         fontsize=8, color=(0.478, 0.478, 0.478))
    doc.set_metadata({
        "title": TITLE,
        "subject": SUB,
        "author": "Claude Code · 2026-12-25",
        "keywords": "Telegram, 群管理, 邀请链接溯源, 入群审批, 反垃圾, Telegram Bot",
        "creator": "Chrome / PyMuPDF",
    })
    doc.save(PDF_OUT, garbage=4, deflate=True)
    doc.close()
    for tmp in (PDF_RAW, HTML_PATH):
        try:
            os.remove(tmp)
        except OSError:
            pass
    print(f"DONE -> {PDF_OUT}  ({os.path.getsize(PDF_OUT) / 1024:.0f} KB, {n} 页)")
    return PDF_OUT


if __name__ == "__main__":
    prepare()
