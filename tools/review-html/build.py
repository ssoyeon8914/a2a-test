#!/usr/bin/env python3
"""Markdown 설계 문서 -> tech-doc-html 톤의 단일 HTML 페이지.

사용법:
  python3 build.py 입력.md 출력.html [--config config.json] [--template template.html]

Markdown 규칙
  # 제목            -> 페이지 제목 (첫 번째 H1)
  H1 아래 ~ 첫 H2 사이의 문단 -> 첫 화면 결론(lead)
  ## 부/장           -> 색 띠 머리의 큰 구획 (상단 링크, 목차 그룹)
  ### 섹션           -> 목차 항목
  #### 소제목        -> 본문 소제목
  - [ ] 항목         -> ☐ 항목
  "Dec 11, 2026 · @name" 같은 Claude Doc 내보내기 바이라인 줄은 자동으로 건너뛴다.

config.json (모두 선택)
  {
    "meta": "작성일 2026-12-11 · 대조 기준 ...",
    "search": "claude:search 메타 설명 2~4문장",
    "cards": [{"title": "효비 측", "text": "...", "tone": "blk"}],
    "figure_html": "<figure class=\\"arch\\">...</figure>",   # 또는
    "figure_file": "figure.html",
    "part_tones": ["soft", "blk", "red", "soft"],
    "part_labels": ["공통", "효비 측", "에이전트 개발 측", "공동"],
    "foot": "원본: ..."
  }
  tone: blk(검정 띠) | red(주홍 띠) | soft(옅은 회색)
"""
import argparse, html, json, os, re, sys

try:
    import markdown
except ImportError:
    sys.exit("python-markdown 이 필요합니다: pip install markdown")

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TPL = os.path.join(HERE, "..", "assets", "template.html")
DEFAULT_TONES = ["soft", "blk", "red", "soft"]

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--config")
ap.add_argument("--template", default=DEFAULT_TPL)
a = ap.parse_args()

cfg = {}
if a.config:
    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)

text = open(a.src, encoding="utf-8").read().replace("\r\n", "\n")
text = text.replace("- [ ] ", "- ☐ ").replace("- [x] ", "- ☑ ")
# 3칸 들여쓴 하위 목록을 python-markdown이 읽는 4칸으로
text = re.sub(r"(?m)^   (?=[-*] |\d+\. )", "    ", text)

m = re.search(r"(?m)^# (.+)$", text)
title = m.group(1).strip() if m else os.path.splitext(os.path.basename(a.src))[0]
after_h1 = text[m.end():] if m else text
first_h2 = re.search(r"(?m)^## ", after_h1)
lead_md = after_h1[: first_h2.start()] if first_h2 else ""
body_md = after_h1[first_h2.start():] if first_h2 else after_h1
# Claude Doc 내보내기 바이라인 제거
lead_md = re.sub(r"(?m)^[A-Z][a-z]{2} \d{1,2}, \d{4}( · .*)?$", "", lead_md)

md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])

def conv(s):
    md.reset()
    return md.convert(s)

def enrich(h):
    h = h.replace("<table>", '<div class="scroll"><table class="stack">').replace("</table>", "</table></div>")
    h = re.sub(r"<pre><code([^>]*)>",
               r'<div class="code"><button class="copy" type="button">복사</button><pre><code\1>', h)
    return h.replace("</code></pre>", "</code></pre></div>")

parts = [p for p in re.split(r"(?m)^## ", body_md) if p.strip()]
tones = cfg.get("part_tones") or [DEFAULT_TONES[i % len(DEFAULT_TONES)] for i in range(len(parts))]
labels = cfg.get("part_labels") or []

links, part_html, nav, toc = [], [], [], []
hid = 0
for i, p in enumerate(parts):
    ptitle, _, rest = p.partition("\n")
    ptitle = ptitle.strip()
    tone = tones[i] if i < len(tones) else "soft"
    pid = f"p{i+1}"
    nm = re.match(r"^(\d+\s*부|\d+)\.\s*(.+)$", ptitle)
    num, name = (nm.group(1), nm.group(2)) if nm else ("", ptitle)
    label = labels[i] if i < len(labels) else (name.split(":")[0][:14])
    h = conv(rest)
    items = []
    def h3(mm):
        global hid
        hid += 1
        sid = f"s{hid}"
        items.append((sid, re.sub(r"<[^>]+>", "", mm.group(1))))
        return f'<h3 id="{sid}">{mm.group(1)}</h3>'
    h = re.sub(r"<h3>(.*?)</h3>", h3, h)
    head = (f'<span class="pnum">{html.escape(num)}</span>' if num else "") + f"<h2>{html.escape(name)}</h2>"
    part_html.append(f'<section class="part t-{tone}" id="{pid}"><header class="phead">{head}</header>'
                     f'<div class="pbody">{enrich(h)}</div></section>')
    nav.append(f'<a href="#{pid}" class="pl t-{tone}">{html.escape(label)}</a>')
    lis = "".join(f'<li><a href="#{sid}">{html.escape(t)}</a></li>' for sid, t in items)
    toc.append(f'<div class="tocg t-{tone}"><a class="toch" href="#{pid}">{html.escape(label)}</a><ol>{lis}</ol></div>')

cards = cfg.get("cards") or []
cards_html = ""
if cards:
    cards_html = '<div class="own">' + "".join(
        f'<div class="o-{c.get("tone","soft")}"><b>{html.escape(c["title"])}</b><p>{html.escape(c["text"])}</p></div>'
        for c in cards) + "</div>"

figure = cfg.get("figure_html", "")
if cfg.get("figure_file"):
    fp = cfg["figure_file"]
    if not os.path.isabs(fp) and a.config:
        fp = os.path.join(os.path.dirname(os.path.abspath(a.config)), fp)
    figure = open(fp, encoding="utf-8").read()

lead_plain = re.sub(r"\s+", " ", re.sub(r"[`*_#>\[\]]", "", lead_md)).strip()
search = cfg.get("search") or (f"{title}. {lead_plain[:300]} 색 띠로 구획을 나눈 기술 설계 문서 페이지.")
foot = cfg.get("foot", "")

tpl = open(a.template, encoding="utf-8").read()
out = (tpl.replace("%%TITLE%%", html.escape(title))
          .replace("%%SEARCH%%", html.escape(search, quote=True))
          .replace("%%META%%", html.escape(cfg.get("meta", "")))
          .replace("%%LEAD%%", conv(lead_md.strip()) if lead_md.strip() else "")
          .replace("%%CARDS%%", cards_html)
          .replace("%%FIGURE%%", figure)
          .replace("%%NAV%%", "".join(nav))
          .replace("%%TOC%%", "".join(toc))
          .replace("%%PARTS%%", "\n".join(part_html))
          .replace("%%FOOT%%", f'<p class="foot">{html.escape(foot)}</p>' if foot else ""))
if not cfg.get("meta"):
    out = out.replace('<p class="meta"></p>', "")
open(a.out, "w", encoding="utf-8").write(out)
print(f"ok: {a.out} ({len(out):,} bytes, {len(parts)} parts, {hid} sections)")
