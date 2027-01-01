"""연동 표준 검토 md를 tech-doc-html 형식의 HTML로 만든다.

실행: .venv/bin/python tools/review-html/build_review.py  (a2a-test 폴더에서, markdown 패키지 필요)
원본 md의 '## 결론' 앞 두 문단을 첫 화면 결론으로 옮기고, 나머지 '##' 구획에 번호를 붙여 build.py에 넘긴다.
"""
import re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / 'docs' / 'A2A_연동표준_검토_v1.2_20270101.md'
OUT = ROOT / 'docs' / 'A2A_연동표준_검토_v1.2_20270101.html'
VERSION = 'v1.2'

t = SRC.read_text(encoding='utf-8')
title = re.search(r'(?m)^# (.+)$', t).group(1)
body = t[t.index('\n## '):]
sections = re.split(r'(?m)^## ', body)[1:]
conclusion = sections[0].split('\n', 1)[1]
lead, _, first_table = conclusion.partition('\n|')
first_table = '|' + first_table

parts = [('먼저 정할 것', first_table)]
for s in sections[1:]:
    head, _, rest = s.partition('\n')
    parts.append((head.strip(), rest))

md = f'# {title}\n\n{lead.strip()}\n\n' + ''.join(f'## {i}. {h}\n{r.rstrip()}\n\n' for i, (h, r) in enumerate(parts, 1))
with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8') as f:
    f.write(md)
subprocess.run([sys.executable, str(HERE / 'build.py'), f.name, str(OUT),
                '--config', str(HERE / 'config.json'), '--template', str(HERE / 'template.html')], check=True)
h = OUT.read_text(encoding='utf-8')
h = re.sub(r'<title>[^<]*</title>', f'<title>{title} {VERSION} (2027-01-01)</title>', h, count=1)
OUT.write_text(h, encoding='utf-8')
