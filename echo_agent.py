"""Echo 에이전트 (포트 9001): 받은 말을 그대로 돌려준다."""

import uvicorn
from starlette.applications import Starlette

from a2a.helpers import get_message_text, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

PORT = 9001


class EchoExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = get_message_text(context.message)
        print(f'[Echo] 받음: {text!r}')
        # 즉시 응답형: Task 없이 Message 하나만 돌려준다.
        await event_queue.enqueue_event(new_text_message(f'ECHO: {text}'))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


card = AgentCard(
    name='Echo Agent',
    description='받은 문장을 그대로 돌려주는 에이전트',
    version='1.0.0',
    default_input_modes=['text/plain'],
    default_output_modes=['text/plain'],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[
        AgentInterface(protocol_binding='JSONRPC', url=f'http://127.0.0.1:{PORT}', protocol_version='1.0')
    ],
    skills=[
        AgentSkill(id='echo', name='Echo', description='입력 문장을 그대로 반환', tags=['echo', '따라', '반복', '그대로'], examples=['안녕'])
    ],
)

handler = DefaultRequestHandler(agent_executor=EchoExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, '/')])

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=PORT)
