# A2A 에이전트 협업 테스트 (v1.16, 2027-01-01)

구성: client.py → **Coordinator(9000)** → 카드로 골라 A2A 호출 → **Echo(9001)** / **Claude(9002)** / **Calc(9003)**
SDK: `a2a-sdk` 1.4.1 (Python 3.12 venv), 프로토콜 1.0, JSON-RPC 바인딩

## 설치

저장소를 새로 받았을 때 한 번만 합니다. Python 3.12가 필요합니다.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 실행

```bash
cd ~/Documents/Workspace/a2a-test
.venv/bin/python echo_agent.py &
.venv/bin/python claude_agent.py &      # ANTHROPIC_API_KEY가 없으면 오류 문장으로 답함
.venv/bin/python calc_agent.py &
.venv/bin/python coordinator_agent.py &
.venv/bin/python client.py "계산 12*7+3"
```

## Coordinator가 에이전트를 고르는 방법

요청이 올 때마다 작업 에이전트 3개의 Agent Card를 조회하고, 카드의 스킬 태그가 요청 문장에 가장 많이 들어 있는 에이전트를 고릅니다. 맞는 태그가 없으면 기본 에이전트(Echo)에 넘깁니다. 카드를 조회하지 못한 에이전트는 후보에서 빠지고, 모두 꺼져 있으면 작업을 `TASK_STATE_FAILED`로 끝냅니다.

| 입력 예 | 고른 에이전트 | 이유 (working 메시지) |
|---|---|---|
| `계산 12*7+3` | Calc → `12*7+3 = 87` | 태그 일치: *, +, 계산 |
| `따라해봐 안녕하세요` | Echo | 태그 일치: 따라 |
| `A2A를 설명해줘` | Claude | 태그 일치: 설명 |
| `오늘 기분 어때?` | Echo | 일치하는 태그 없음 → 기본 에이전트 |

| 환경변수 | 기본값 | 뜻 |
|---|---|---|
| `WORKER_URLS` | `http://127.0.0.1:9001,…9002,…9003` | 후보 에이전트 주소 (쉼표 구분) |
| `DEFAULT_WORKER_URL` | `http://127.0.0.1:9001` | 맞는 태그가 없을 때 넘길 곳 |
| `WORKER_URL` | 없음 | 지정하면 고르지 않고 이 에이전트에만 넘김 |

태그를 바꾸려면 각 에이전트 파일의 `AgentSkill(tags=[...])`를 고치고 그 에이전트만 다시 켜면 됩니다. Coordinator는 매번 카드를 새로 조회하므로 다시 켤 필요가 없습니다.

## Claude 에이전트

`export ANTHROPIC_API_KEY=sk-ant-...`를 실행한 뒤 `claude_agent.py`를 다시 켭니다. 모델은 `claude-opus-5-5`이고 `CLAUDE_MODEL` 환경변수로 바꿀 수 있습니다. 짧은 대화라 effort는 `low`로 두었고, 안전 분류기가 거절하면 서버가 대체 모델로 다시 시도하도록 `fallbacks: "default"`를 켰습니다.

## curl로 직접 확인

```bash
# Agent Card
curl -s localhost:9001/.well-known/agent-card.json
# 메시지 전송 (1.0 메서드명: SendMessage, 헤더 A2A-Version 필요)
curl -s localhost:9001/ -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"role":"ROLE_USER","messageId":"m1","parts":[{"text":"hi"}]}}}'
```

## A2A Inspector (웹 화면 확인)

현재 Inspector는 Go로 만든 단일 실행 파일입니다(v1.0.0-alpha). 설치 방법은 둘 중 하나를 고릅니다.

1. https://github.com/a2aproject/a2a-inspector/releases 에서 macOS(arm64) 압축 파일을 받고, `checksums.txt`로 검증한 뒤 `a2a-inspector`를 PATH에 둡니다.
2. `brew install go`를 한 뒤 `go install github.com/a2aproject/a2a-inspector@v1.0.0-alpha.2`를 실행합니다.

이 폴더에는 1번 방법으로 `tools/inspector-dl/a2a-inspector`(1.0.0-alpha.2, darwin_arm64, 체크섬 OK)를 받아 두었습니다.

```bash
tools/inspector-dl/a2a-inspector -a localhost:9000   # 출력된 http://127.0.0.1:8080/?token=... 주소로 접속
```
화면 구성: 가운데에 카드 내용과 검증 결과(No problems), 오른쪽에 Chat / Tasks / Traffic(실제 JSON-RPC 송수신) / Validation 탭이 있습니다.
Coordinator(9000)와 Echo(9001)를 각각 열어 카드 검증과 메시지 송수신을 확인합니다.

## 파일

| 파일 | 역할 |
|---|---|
| echo_agent.py | 받은 문장을 Message 하나로 즉시 돌려줌 |
| coordinator_agent.py | Task를 만들고, 작업 에이전트 카드를 조회해 하나를 고른 뒤 A2A로 호출하고, 결과를 Artifact로 담아 COMPLETED 처리 |
| calc_agent.py | 문장 속 사칙연산 식을 계산 (포트 9003, 키 불필요). 거듭제곱은 막아 둠 |
| claude_agent.py | 받은 질문을 Claude API에 보내 답을 Message로 돌려줌 (포트 9002) |
| client.py | Coordinator 카드를 조회한 뒤 스트리밍으로 전송하고 이벤트를 출력 |
| requirements.txt | 실행과 문서 빌드에 쓰는 Python 패키지와 버전 |
| docs/ | 가이드, 검토 문서, 작업 기록. 그림은 `docs/diagrams/`, 캡처는 `docs/screenshots/` |
| tools/ | HTML 문서 빌드 스크립트와 A2A Inspector |

## 관련 문서

| 문서 | 내용 |
|---|---|
| [A2A Inspector 사용 가이드](docs/A2A_Inspector_사용가이드_v1.4_20261229.md) | Inspector 설치와 사용법, 단계별 테스트 입력값과 기대 결과, 캡처 12장 |
| [A2A Inspector 화면 가이드 (HTML)](docs/A2A_Inspector_화면가이드_v1.1_20261229.html) | 캡처 위 번호를 따라 단계별로 진행하는 HTML 가이드 |
| [A2A 순서도](docs/diagrams/A2A_순서도_v1.2_20270101.html) | A2A 기본 개념(카드, Message와 Part, Task, context ID, Artifact, 결과 받는 방법)과 요청 하나가 client → Coordinator → Calc를 오가는 9단계, 코드 위치 |
| [A2A 구조도](docs/diagrams/A2A_구조도_v1.2_20270101.html) | 에이전트 4개와 Inspector의 역할, 포트, 스킬 태그, 바꿔 보는 방법 |
| [A2A 상태도](docs/diagrams/A2A_상태도_v1.2_20270101.html) | Task가 submitted → working → completed/failed로 바뀌는 과정, 실패 조건, 끝 상태와 멈춤 상태 구분 |
| [A2A 테스트 작업 기록](docs/A2A_테스트_작업기록_v1.20_20270101.md) | 이 테스트를 만들면서 요청한 내용과 처리 결과를 순서대로 적은 기록 |
| [A2A 연동 표준 채택 검토](docs/A2A_연동표준_검토_v1.2_20270101.md) | 다른 서비스 에이전트와의 연동 규격을 A2A로 통일할 때 정해야 할 것과 개선 방안 |
| [A2A 연동 표준 채택 검토 (HTML)](docs/A2A_연동표준_검토_v1.2_20270101.html) | 같은 내용을 구획별 색 띠와 목차로 읽기 편하게 만든 HTML판 |
