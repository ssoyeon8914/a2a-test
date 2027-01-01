# A2A Inspector 사용 가이드

v1.6 · 2027-01-02 · 기준 버전: a2a-inspector 1.0.0-alpha.2 (macOS arm64)

A2A Inspector는 A2A 에이전트의 카드가 규격에 맞는지 확인하고, 브라우저에서 메시지를 보내 응답을 살펴보는 도구입니다. 이 문서는 `a2a-test` 폴더의 에이전트 4개를 예로 듭니다. Coordinator(9000)가 요청을 받아 Echo(9001), Claude(9002), Calc(9003) 중 하나를 골라 일을 넘깁니다.

## 1. 실행

에이전트를 먼저 켭니다. Inspector는 에이전트에 접속만 하고, 에이전트를 대신 띄워 주지는 않습니다. Inspector 실행 파일은 저장소에 없으므로, 새로 받은 저장소라면 README의 설치 방법대로 먼저 받습니다.

```bash
cd ~/Documents/Workspace/a2a-test
.venv/bin/python echo_agent.py &
.venv/bin/python claude_agent.py &      # API 키나 로그인 정보가 없으면 오류 문장으로 답함
.venv/bin/python calc_agent.py &
.venv/bin/python coordinator_agent.py &
tools/inspector-dl/a2a-inspector -a localhost:9000
```

실행하면 터미널에 `http://127.0.0.1:8080/?token=...` 주소가 찍히고 브라우저가 열립니다. 토큰은 실행할 때마다 바뀌므로, 브라우저가 열리지 않으면 터미널에 찍힌 주소를 그대로 복사해 여세요. `-a`를 빼고 실행하면 빈 화면에서 시작합니다.

| 옵션 | 용도 |
|---|---|
| `-a localhost:9000` | 시작할 때 해당 에이전트의 카드를 엽니다 |
| `--auth "Bearer <토큰>"` | 인증이 필요한 에이전트에 토큰을 보냅니다 |
| `--port 8081` | 8080 포트가 이미 쓰이고 있을 때 다른 포트로 띄웁니다 |
| `--no-open` | 브라우저를 자동으로 열지 않습니다 |

종료하려면 Inspector를 띄운 터미널에서 Ctrl+C를 누르거나 `pkill -f a2a-inspector`를 실행합니다.

## 2. 화면 구성

화면은 세 영역으로 나뉩니다.

| 영역 | 들어 있는 것 |
|---|---|
| 왼쪽 Agents | 에이전트 추가, 저장된 에이전트 목록, Host agent |
| 가운데 Agent card | 카드 내용, 검증 결과, 접속 방식(Interface), 인증·헤더 설정 |
| 오른쪽 Details | Chat, Tasks, Traffic, Validation 탭 |

상단의 Agents, Details 버튼으로 양쪽 패널을 접거나 펼 수 있습니다.

## 3. 에이전트 추가

왼쪽 **Agent card URL** 칸에 `localhost:9001`처럼 호스트만 적고 **Add**를 누릅니다. 경로를 적지 않으면 Inspector가 `/.well-known/agent-card.json`에서 카드를 찾습니다.

추가한 에이전트는 Saved agents 목록에 남습니다. 목록에는 이름과 함께 `v1.0 · No problems` 같은 검증 상태가 표시됩니다. 목록은 브라우저에 저장되므로, 같은 주소(127.0.0.1:8080)로 다시 열면 그대로 보입니다. 다만 인증 정보는 저장되지 않아서 새로고침할 때마다 다시 넣어야 합니다.

## 4. 카드 확인

가운데 영역에서 볼 것은 세 가지입니다.

1. **검증 배지**: 제목 아래에 `No problems`가 보이면 카드가 규격에 맞습니다. 문제가 있으면 개수가 표시되고, 오른쪽 Validation 탭에서 내용을 볼 수 있습니다.
2. **Interface 표**: 카드에 적힌 접속 방식(JSONRPC, HTTP+JSON, GRPC)과 주소입니다. 여러 개면 메시지를 보낼 방식을 라디오 버튼으로 고릅니다.
3. **Connection**: Auth에서 None, Bearer token, Basic, API key 중 하나를 고르고, 필요하면 **Add header**로 헤더를 추가합니다. 이번 테스트 에이전트는 인증이 없으니 None으로 둡니다.

카드를 고쳐 보고 싶으면 **Edit a copy**를 누릅니다. 복사본이 편집기에 열리고, 입력하는 동안 규격 위반이 그 자리에 표시됩니다. 원래 에이전트의 카드는 바뀌지 않습니다.

## 5. 메시지 보내기 (Chat 탭)

1. 오른쪽 **Chat** 탭 아래쪽 입력란에 문장을 적습니다.
2. Enter나 **Send**를 누릅니다. 줄을 바꾸려면 Shift+Enter를 누릅니다.

Coordinator에 보내면 응답이 아래 순서로 쌓입니다.

| 순서 | 표시 | 의미 |
|---|---|---|
| 1 | Task · submitted | 에이전트가 작업을 접수함 |
| 2 | Status update · working | "Echo Agent에 위임 중... (일치하는 태그 없음 → 기본 에이전트)" |
| 3 | Artifact update | Echo의 응답을 담은 결과물 |
| 4 | Status update · completed | 작업 끝 |

응답마다 붙는 `No problems`는 그 메시지가 규격에 맞는다는 뜻입니다. **Raw JSON**을 펼치면 원문을, **Wire traffic**을 누르면 해당 요청과 응답을 볼 수 있습니다.

| 옵션 | 설명 |
|---|---|
| Stream | 켜면 진행 상황을 단계별로 받고, 끄면 최종 결과만 한 번에 받습니다 |
| Raw JSONRPC 1.0 message | 문장 대신 JSON-RPC 요청 본문을 직접 적어 보냅니다 |
| Attachments, data and metadata | 파일, 구조화 데이터, 메타데이터를 함께 보냅니다 |
| Push notifications | 에이전트가 결과를 웹훅으로 보내게 합니다. 에이전트가 이 기능을 지원해야 합니다 |

**New conversation**을 누르면 새 대화(새 Context ID)로 시작합니다. 같은 대화를 이어 가면 에이전트는 앞의 메시지와 같은 Context ID로 받습니다.

## 6. 나머지 탭

**Tasks** 탭은 이 대화에서 생긴 작업 목록과 각 작업의 상태입니다.

**Traffic** 탭은 Inspector와 에이전트 사이에 실제로 오간 HTTP 요청과 응답 원문입니다. A2A가 어떤 JSON을 주고받는지 알고 싶을 때 가장 먼저 볼 곳입니다. 요청을 하나 골라 **Edit and resend**를 누르면 메서드, 헤더, 본문을 고쳐 다시 보낼 수 있습니다. 일부러 잘못된 JSON을 보내 에이전트가 오류를 어떻게 돌려주는지 볼 때 씁니다. 다시 보낸 요청은 Chat 대화에는 섞이지 않습니다.

**Validation** 탭은 카드와 메시지의 규격 위반 목록입니다. 이번 테스트에서는 비어 있습니다.

## 7. 해 볼 만한 확인

| 확인할 것 | 방법 |
|---|---|
| 두 에이전트의 응답 방식 차이 | Echo(9001)를 추가해 메시지를 보냅니다. Echo는 Task 없이 Message 하나로 바로 답하고, Coordinator는 Task를 만들어 상태를 바꿔 가며 답합니다 |
| 스트리밍 여부에 따른 차이 | Stream을 끄고 같은 문장을 보내 응답 개수를 비교합니다 |
| 오류 응답 | Traffic에서 요청을 골라 `method`를 없는 이름으로 바꿔 다시 보냅니다 |
| 카드 규격 | Edit a copy에서 `name`을 지워 보고 어떤 경고가 뜨는지 봅니다 |

## 8. 주의할 점

왼쪽의 Host agent는 Gemini가 내 에이전트들에게 일을 나눠 맡기는 기능입니다. Inspector를 실행한 환경에 `GOOGLE_API_KEY`나 `GEMINI_API_KEY`가 있거나, Vertex AI 설정(`GOOGLE_GENAI_USE_VERTEXAI=true`와 `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`)이 있을 때만 켜집니다. Host agent와 대화하면 내가 보낸 메시지, 에이전트 응답, 카드의 이름·설명·스킬이 Gemini로 넘어갑니다. 사내 데이터로 테스트할 때는 쓰지 마세요.

Claude 에이전트는 `ANTHROPIC_API_KEY`가 없으면 `~/.config/anthropic`의 로그인 정보를 씁니다. 키를 설정하지 않아도 보낸 문장이 Claude API로 넘어갈 수 있으니 사내 데이터를 넣지 마세요.

Inspector는 기본적으로 127.0.0.1에서만 열립니다. `--host`로 다른 주소를 지정하면 다른 PC에서도 접속할 수 있으니 사내망에서는 이 값을 바꾸지 마세요.

1.0.0-alpha.2는 정식 출시 전 버전입니다. 이후 버전에서는 화면 구성이나 옵션이 달라질 수 있습니다.

## 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 카드가 "Fetching card…"에서 멈춤 | 에이전트가 켜져 있는지 `curl localhost:9000/.well-known/agent-card.json`으로 확인하고, 페이지를 새로고침합니다 |
| 브라우저에서 접속이 거부됨 | 토큰이 붙은 주소로 처음 열어야 합니다. Inspector를 다시 켰다면 새 토큰 주소를 씁니다 |
| Inspector가 바로 종료됨 | 8080 포트를 다른 프로그램이 쓰고 있을 수 있습니다. `lsof -i :8080`으로 확인한 뒤 `pkill -f a2a-inspector`로 기존 Inspector를 끄거나 `--port`로 포트를 바꿉니다 |
| 메시지를 보내면 오류 | Traffic 탭에서 응답 원문을 보고, 에이전트를 띄운 터미널에 찍힌 로그를 함께 확인합니다 |

## 테스트 가이드

아래 순서대로 입력하고 결과를 확인합니다. 0단계에서 에이전트 4개를 모두 켜 둡니다. 8단계만 API 키나 로그인 정보가 있어야 합니다.

### 준비

| 단계 | 입력 | 기대 결과 |
|---|---|---|
| 0-1 | `.venv/bin/python echo_agent.py &` | Echo가 9001 포트에서 실행됨 |
| 0-2 | `.venv/bin/python claude_agent.py &` | Claude가 9002 포트에서 실행됨 (키가 없어도 실행은 됨) |
| 0-3 | `.venv/bin/python calc_agent.py &` | Calc가 9003 포트에서 실행됨 |
| 0-4 | `.venv/bin/python coordinator_agent.py &` | Coordinator가 9000 포트에서 실행됨 |
| 0-5 | `tools/inspector-dl/a2a-inspector -a localhost:9000` | 브라우저가 열리고 Coordinator Agent 카드가 보임 |

### 화면 테스트

| 단계 | 위치 | 입력 | 기대 결과 |
|---|---|---|---|
| 1 | 카드 제목 아래 | (보기만 함) | `Card v1.0`, `No problems` 배지 |
| 2 | Chat 입력란 | `안녕하세요` → Send | submitted → working → Artifact `[Coordinator 정리] Echo Agent 응답 = ECHO: 안녕하세요` → completed |
| 3~7 | 아래 "3~7단계 상세 절차" 참고 | | |

![1단계: Coordinator 카드](screenshots/step1_coord_card.png)

![2단계: Coordinator에 안녕하세요를 보낸 결과](screenshots/step2_coord_chat.png)

### 3~7단계 상세 절차

사진은 `screenshots/` 폴더에 있고, 2026-12-28~29에 지금 화면으로 다시 찍었습니다.

#### 3단계. Echo 에이전트 추가

1. 왼쪽 Agents 패널 맨 위의 **Agent card URL** 입력칸을 클릭합니다.
2. `localhost:9001`을 입력합니다. 입력하면 회색이던 **Add** 버튼이 눌리는 상태로 바뀝니다.
3. **Add**를 누릅니다.

확인: SAVED AGENTS 목록에 `Echo Agent`가 추가되고, 그 아래에 `v1.0 · No problems`가 표시됩니다. 가운데 영역은 Echo Agent 카드로 바뀝니다.

![3단계: Echo 추가 후](screenshots/step3_echo_added.png)

#### 4단계. Echo에 메시지 보내기

1. SAVED AGENTS에서 **Echo Agent**를 클릭합니다. 가운데 제목이 `Echo Agent`인지 확인합니다.
2. 오른쪽 **Chat** 탭 아래쪽의 입력칸(`Message to the agent`)에 `echo test`를 입력합니다.
3. **Send**를 누르거나 Enter를 누릅니다.

확인: `Agent · Message · No problems` 응답 하나만 오고, 내용은 `ECHO: echo test`입니다. Coordinator와 달리 submitted, working 같은 상태 표시가 없습니다. Echo는 작업(Task)을 만들지 않고 바로 답하기 때문입니다.

![4단계: Echo 응답](screenshots/step4_echo_chat.png)

#### 5단계. Stream 끄고 보내기

1. SAVED AGENTS에서 **Coordinator Agent**를 클릭합니다.
2. 비교 대상을 만들기 위해 Stream이 켜진 상태로 `안녕하세요`를 먼저 보냅니다. 응답 4개(submitted, working, Artifact update, completed)가 차례로 쌓입니다.
3. 입력칸 아래 **Stream** 체크박스를 한 번 눌러 체크를 해제합니다. 두 번 누르면 다시 켜지니 체크 표시가 사라졌는지 확인합니다.
4. `stream off`를 입력하고 **Send**를 누릅니다.

확인: 응답이 `Agent · Task · completed` 하나로 오고, 그 안에 `완료`와 Artifact `[Coordinator 정리] Echo Agent 응답 = ECHO: stream off`가 함께 들어 있습니다. 내가 보낸 메시지 옆의 `stream` 표시도 없습니다.

![5단계: Stream 끄고 보낸 결과](screenshots/step5_stream_off.png)

#### 6단계. 잘못된 요청을 고쳐 다시 보내기

1. 오른쪽 위 **Traffic** 탭을 누릅니다. 요청 목록이 나오며 맨 위가 가장 최근 요청입니다.
2. 5단계에서 Stream을 켜고 보낸 요청, 즉 `200  POST /  … · 4 events` 줄을 누릅니다. 맨 위 줄(이벤트 수 없음)은 Stream을 끄고 보낸 요청입니다.
3. 펼쳐진 상세 화면에서 **Edit and resend**를 누릅니다. Method, URL, Headers, Body 편집칸이 나옵니다.

   ![6단계: Traffic 상세](screenshots/step6a_traffic_detail.png)

   ![6단계: Edit and resend 편집칸](screenshots/step6b_edit_resend.png)

4. **Body** 칸에서 `"method": "SendStreamingMessage"`를 찾아 `"method": "WrongMethod"`로 고칩니다. 다른 부분은 그대로 둡니다.
5. Body 아래 **Send**를 누릅니다. Close 버튼 옆에 있는 Send입니다.

확인: 편집칸 아래에 `Resent · Error · MethodNotFoundError`, `code -32601`, `Method not found`가 표시됩니다. 에이전트가 없는 메서드를 규격대로 거절한 것입니다. Chat 탭으로 돌아가 보면 이 요청은 대화에 추가되지 않았습니다.

![6단계: 다시 보낸 결과](screenshots/step6c_method_not_found.png)

#### 7단계. 카드 복사본 편집

1. 가운데 카드 영역에서 Coordinator Agent 제목 아래의 **Edit a copy**를 누릅니다.
2. 카드 JSON 편집기가 열립니다. 이때 SAVED AGENTS 맨 아래에 `Coordinator Agent · Card in the catalog` 항목이 새로 생깁니다. 이것이 복사본입니다.

   ![7단계: 편집기를 연 직후](screenshots/step7a_edit_copy.png)

3. 편집기 2번째 줄 `"name": "Coordinator Agent",`를 클릭하고 줄 전체를 지웁니다. 마우스로 줄을 드래그해 Delete 키를 누르거나, 줄을 클릭한 뒤 ⌘+Shift+K를 누릅니다.
4. 1번째 줄 왼쪽에 생긴 빨간 점에 마우스를 올립니다.

확인: 제목 아래 배지가 `No problems`에서 `1 error`, `Unsaved changes`로 바뀝니다. 빨간 점의 설명은 `name: Required field "name" is missing.`입니다.

![7단계: name 줄을 지운 뒤](screenshots/step7b_name_removed.png)

![7단계: 빨간 점 설명](screenshots/step7c_error_tooltip.png)

마무리:

1. **Discard changes**를 눌러 편집한 내용을 버립니다.
2. **Close editor**를 누릅니다.
3. SAVED AGENTS의 `Card in the catalog` 항목 오른쪽 **×**를 눌러 복사본을 지웁니다.

복사본만 바뀌므로 실제 Coordinator 에이전트의 카드는 바뀌지 않습니다. 오른쪽 Validation 탭은 저장된 카드를 검사한 결과이므로, 편집 중에 생긴 오류는 편집기의 빨간 점과 배지로 확인합니다.

### 에이전트 선택 테스트

Coordinator는 요청마다 작업 에이전트 3개의 카드를 조회합니다. 카드의 스킬 태그가 요청 문장에 가장 많이 들어 있는 에이전트를 고르고, 맞는 태그가 없으면 기본 에이전트인 Echo에 넘깁니다. 고른 이유는 working 상태 메시지에 괄호로 표시됩니다.

| 에이전트 | 카드의 스킬 태그 |
|---|---|
| Echo (기본) | `echo` `따라` `반복` `그대로` |
| Claude | `claude` `설명` `질문` `요약` `알려` |
| Calc | `계산` `calc` `더하기` `빼기` `곱하기` `나누기` `+` `*` `/` `×` `÷` |

Inspector에서 **Coordinator Agent**를 선택하고 Chat 입력칸에 아래 문장을 하나씩 보냅니다.

| 단계 | 입력 | working 메시지 | Artifact 결과 |
|---|---|---|---|
| C-1 | `계산 12*7+3` | `Calc Agent에 위임 중... (태그 일치: *, +, 계산)` | `Calc Agent 응답 = 12*7+3 = 87` |
| C-2 | `(100-25)/5` | `Calc Agent에 위임 중... (태그 일치: /)` | `Calc Agent 응답 = (100-25)/5 = 15` |
| C-3 | `10/0` | `Calc Agent에 위임 중... (태그 일치: /)` | `Calc Agent 응답 = 10/0 → 0으로 나눌 수 없습니다.` |
| C-4 | `따라해봐 안녕하세요` | `Echo Agent에 위임 중... (태그 일치: 따라)` | `Echo Agent 응답 = ECHO: 따라해봐 안녕하세요` |
| C-5 | `A2A를 설명해줘` | `Claude Agent에 위임 중... (태그 일치: 설명)` | Claude 답변. API 키와 로그인 정보가 모두 없으면 `[오류] Claude 인증 정보가 없습니다...` |
| C-6 | `오늘 기분 어때?` | `Echo Agent에 위임 중... (일치하는 태그 없음 → 기본 에이전트)` | `Echo Agent 응답 = ECHO: 오늘 기분 어때?` |

Calc 카드도 확인하려면 왼쪽 Agent card URL에 `localhost:9003`을 넣고 Add를 누릅니다. `v1.0 · No problems`가 표시되면 정상입니다.

![C단계: Calc에 위임한 결과](screenshots/stepC_routing_calc.png)

### Claude 연결 테스트 (선택)

| 단계 | 입력 | 기대 결과 |
|---|---|---|
| 8-1 | `export ANTHROPIC_API_KEY=<본인 키>` 후 (`~/.config/anthropic`에 로그인 정보가 있으면 생략 가능) `.venv/bin/python claude_agent.py &` | Claude 에이전트가 9002 포트에서 실행됨 |
| 8-2 | (Coordinator는 다시 켤 필요 없음) | 요청에 `설명`, `질문` 같은 태그가 있으면 Coordinator가 Claude를 고름 |
| 8-3 | Inspector에서 Coordinator 선택 → `A2A 프로토콜을 한 문장으로 설명해줘` → Send | Artifact에 `[Coordinator 정리] Claude Agent 응답 = ...` 형태로 Claude의 한국어 답변 |

![8단계: Claude가 답한 결과](screenshots/step8_claude_answer.png)

사진은 응답 4개 가운데 아래쪽 2개(Artifact, completed)입니다. 위로 올리면 submitted와 `Claude Agent에 위임 중... (태그 일치: 설명)`이 보입니다.

### 오류 상황 테스트 (선택)

| 단계 | 입력 | 기대 결과 |
|---|---|---|
| 9-1 | `pkill -f claude_agent.py` 후 `env -u ANTHROPIC_API_KEY HOME=/tmp/no-login .venv/bin/python claude_agent.py &`로 키와 로그인 정보 없이 켜고 8-3과 같은 메시지 전송 | `[오류] Claude 인증 정보가 없습니다...` 응답 후 completed |
| 9-2 | `pkill -f claude_agent.py` 후 8-3과 같은 메시지 전송 | Claude 카드를 찾지 못해 후보에서 빠짐. `Echo Agent에 위임 중... (일치하는 태그 없음 → 기본 에이전트)` 후 Echo가 답함 |
| 9-3 | `pkill -f echo_agent.py; pkill -f calc_agent.py` 후 아무 메시지 전송 (Claude도 꺼진 상태) | working 없이 `failed` 상태와 `사용할 수 있는 작업 에이전트가 없습니다: ...` 메시지 |

### 정리

| 입력 | 결과 |
|---|---|
| `pkill -f "_agent.py"; pkill -f a2a-inspector` | 에이전트와 Inspector가 모두 종료됨 |

1~7단계는 2026-12-28에 Inspector 화면에서 직접 실행해 확인했습니다. C-1~C-6과 9-1~9-3단계는 같은 날 `client.py`로 확인했고, 이 가운데 `계산 (3+4)*5`는 Inspector 화면에서도 확인했습니다. C-1~C-6, 9-1~9-3단계는 2027-01-01에 `client.py`로 다시 확인했습니다. 8단계는 2027-01-02에 Inspector 화면에서 확인했습니다. 이때 API 키 대신 로그인 정보를 썼으므로 8-1의 키 설정 방법은 아직 확인하지 않았습니다. 문서의 사진 13장 가운데 8단계 사진은 2027-01-02에, 나머지 12장은 2026-12-28~29에 찍은 것입니다.
