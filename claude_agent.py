"""Claude 에이전트 (포트 9002): 받은 질문을 Claude에 보내 답을 돌려준다.

필요: ANTHROPIC_API_KEY 환경변수 (없으면 SDK가 ~/.config/anthropic의 로그인 정보를 쓴다)
"""

import os

import anthropic
import uvicorn
from starlette.applications import Starlette

from a2a.helpers import get_message_text, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

PORT = 9002
MODEL = os.environ.get('CLAUDE_MODEL', 'claude-opus-5-5')
SYSTEM = '너는 A2A 테스트용 도우미다. 한국어로 3문장 이내로 짧게 답한다.'

client = anthropic.AsyncAnthropic()  # ANTHROPIC_API_KEY → 로그인 정보 순으로 읽는다


async def ask_claude(text: str) -> str:
    response = await client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={'effort': 'low'},  # 짧은 대화용
        betas=['server-side-fallback-2026-07-01'],
        fallbacks='default',  # 안전 분류기가 거절하면 서버가 대체 모델로 재시도
        messages=[{'role': 'user', 'content': text}],
    )
    if response.stop_reason == 'refusal':
        return '[Claude가 이 요청에 답하지 않았습니다]'
    return ''.join(b.text for b in response.content if b.type == 'text')


class ClaudeExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = get_message_text(context.message)
        print(f'[Claude] 받음: {text!r}')
        try:
            answer = await ask_claude(text)
        except anthropic.AuthenticationError:
            answer = '[오류] ANTHROPIC_API_KEY가 없거나 올바르지 않습니다.'
        except anthropic.RateLimitError:
            answer = '[오류] 요청 한도를 넘었습니다. 잠시 뒤 다시 시도하세요.'
        except anthropic.APIStatusError as e:
            answer = f'[오류] Claude API {e.status_code}: {e.message}'
        except anthropic.APIConnectionError:
            answer = '[오류] Claude API에 연결하지 못했습니다(네트워크/프록시 확인).'
        except TypeError:  # SDK는 인증 정보가 전혀 없으면 요청 직전에 TypeError를 낸다
            answer = '[오류] Claude 인증 정보가 없습니다. ANTHROPIC_API_KEY를 설정하세요.'
        print(f'[Claude] 응답: {answer!r}')
        await event_queue.enqueue_event(new_text_message(answer))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


card = AgentCard(
    name='Claude Agent',
    description='질문을 Claude에 보내 짧게 답하는 에이전트',
    version='1.0.0',
    default_input_modes=['text/plain'],
    default_output_modes=['text/plain'],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[
        AgentInterface(protocol_binding='JSONRPC', url=f'http://127.0.0.1:{PORT}', protocol_version='1.0')
    ],
    skills=[
        AgentSkill(
            id='answer', name='Answer', description='질문에 한국어로 짧게 답함', tags=['claude', '설명', '질문', '요약', '알려'],
            examples=['A2A가 뭐야?'],
        )
    ],
)

handler = DefaultRequestHandler(agent_executor=ClaudeExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, '/')])

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=PORT)
