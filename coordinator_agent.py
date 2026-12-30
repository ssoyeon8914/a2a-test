"""Coordinator 에이전트 (포트 9000): 요청에 맞는 작업 에이전트를 골라 A2A로 넘기고 결과를 정리해 돌려준다.

고르는 방법: 요청마다 작업 에이전트들의 Agent Card를 조회하고, 카드의 스킬 태그가 요청 문장에
가장 많이 들어 있는 에이전트를 고른다. 일치하는 태그가 없으면 기본 에이전트(DEFAULT_WORKER_URL)에 넘긴다.

환경변수
- WORKER_URLS: 작업 에이전트 주소 목록, 쉼표 구분 (기본 Echo 9001, Claude 9002, Calc 9003)
- DEFAULT_WORKER_URL: 일치하는 태그가 없을 때 넘길 곳 (기본 Echo 9001, 꺼져 있으면 목록의 첫 에이전트)
- WORKER_URL: 지정하면 고르지 않고 이 에이전트 하나에만 넘긴다 (이전 방식)
"""

import os

import httpx
import uvicorn
from starlette.applications import Starlette

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import (
    get_message_text,
    get_stream_response_text,
    new_task_from_user_message,
    new_text_message,
    new_text_part,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    Role,
    SendMessageRequest,
    TaskState,
)

PORT = 9000
if os.environ.get('WORKER_URL'):
    WORKER_URLS = [os.environ['WORKER_URL']]
else:
    WORKER_URLS = os.environ.get(
        'WORKER_URLS', 'http://127.0.0.1:9001,http://127.0.0.1:9002,http://127.0.0.1:9003'
    ).split(',')
DEFAULT_WORKER_URL = os.environ.get('DEFAULT_WORKER_URL', 'http://127.0.0.1:9001')


async def discover() -> list[tuple[str, AgentCard]]:
    """작업 에이전트들의 카드를 조회한다. 꺼져 있는 에이전트는 건너뛴다."""
    found = []
    async with httpx.AsyncClient(timeout=3) as http:
        for url in WORKER_URLS:
            try:
                found.append((url, await A2ACardResolver(httpx_client=http, base_url=url).get_agent_card()))
            except Exception as e:
                print(f'[Coordinator] 카드 조회 실패, 건너뜀: {url} ({e.__class__.__name__})')
    return found


def choose(text: str, agents: list[tuple[str, AgentCard]]) -> tuple[AgentCard, str]:
    """카드의 스킬 태그와 요청 문장을 비교해 에이전트를 고른다. (카드, 고른 이유)를 돌려준다."""
    lowered = text.lower()
    best, best_hits = None, []
    for url, card in agents:
        hits = sorted({t for skill in card.skills for t in skill.tags if t.lower() in lowered})
        if len(hits) > len(best_hits):
            best, best_hits = card, hits
    if best:
        return best, f'태그 일치: {", ".join(best_hits)}'
    default = next((c for u, c in agents if u == DEFAULT_WORKER_URL), None)
    if default:
        return default, '일치하는 태그 없음 → 기본 에이전트'
    return agents[0][1], '일치하는 태그 없음, 기본 에이전트가 꺼져 있음 → 목록의 첫 에이전트'


async def send(card: AgentCard, text: str) -> str:
    client = await create_client(agent=card, client_config=ClientConfig(streaming=False))
    try:
        req = SendMessageRequest(message=new_text_message(text, role=Role.ROLE_USER))
        replies = [get_stream_response_text(r) async for r in client.send_message(req)]
    finally:
        await client.close()
    return '\n'.join(r for r in replies if r)


class CoordinatorExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        if not context.current_task:
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id, context_id=task.context_id)

        text = get_message_text(context.message)
        print(f'[Coordinator] 받음: {text!r}')
        agents = await discover()
        if not agents:
            await updater.update_status(
                state=TaskState.TASK_STATE_FAILED,
                message=new_text_message(f'사용할 수 있는 작업 에이전트가 없습니다: {", ".join(WORKER_URLS)}'),
            )
            return
        worker, reason = choose(text, agents)
        print(f'[Coordinator] 후보 {[c.name for _, c in agents]} → {worker.name} ({reason})')
        await updater.update_status(
            state=TaskState.TASK_STATE_WORKING,
            message=new_text_message(f'{worker.name}에 위임 중... ({reason})'),
        )

        try:
            reply = await send(worker, text)
        except Exception as e:  # 고른 에이전트가 오류를 돌려준 경우
            print(f'[Coordinator] 위임 실패: {e!r}')
            await updater.update_status(
                state=TaskState.TASK_STATE_FAILED,
                message=new_text_message(f'{worker.name} 호출 실패: {e}'),
            )
            return
        worker_name = worker.name
        print(f'[Coordinator] {worker_name} 응답: {reply!r}')

        await updater.add_artifact(parts=[new_text_part(text=f'[Coordinator 정리] {worker_name} 응답 = {reply}')])
        await updater.update_status(state=TaskState.TASK_STATE_COMPLETED, message=new_text_message('완료'))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


card = AgentCard(
    name='Coordinator Agent',
    description='요청에 맞는 작업 에이전트(Echo, Claude, Calc)를 카드로 찾아 위임하고 결과를 정리하는 에이전트',
    version='1.0.0',
    default_input_modes=['text/plain'],
    default_output_modes=['text/plain'],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[
        AgentInterface(protocol_binding='JSONRPC', url=f'http://127.0.0.1:{PORT}', protocol_version='1.0')
    ],
    skills=[
        AgentSkill(
            id='delegate',
            name='Delegate',
            description='작업 에이전트 카드의 스킬 태그로 맡길 곳을 골라 일을 넘김',
            tags=['orchestration'],
            examples=['안녕하세요'],
        )
    ],
)

handler = DefaultRequestHandler(agent_executor=CoordinatorExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, '/')])

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=PORT)
