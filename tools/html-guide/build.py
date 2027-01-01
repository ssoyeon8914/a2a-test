"""template.html의 {{img:경로}}를 base64 이미지로 바꿔 단일 HTML 가이드를 만든다.

실행: python3 tools/html-guide/build.py  (a2a-test 폴더에서)
"""

import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).with_name('template.html')
OUT = ROOT / 'docs' / 'A2A_Inspector_화면가이드_v1.3_20270102.html'


def embed(m: re.Match) -> str:
    path = ROOT / 'docs' / m.group(1)
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{path.name}">'


html = re.sub(r'\{\{img:([^}]+)\}\}', embed, SRC.read_text(encoding='utf-8'))
OUT.write_text(html, encoding='utf-8')
print(f'{OUT.name} ({OUT.stat().st_size // 1024} KB)')
