"""Calc 에이전트 (포트 9003): 문장 속 사칙연산 식을 계산해 돌려준다. (API 키 불필요)"""

import ast
import operator
import re

import uvicorn
from starlette.applications import Starlette

from a2a.helpers import get_message_text, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill

PORT = 9003

# 거듭제곱(**)은 매우 큰 수로 서버를 멈추게 할 수 있어 허용하지 않는다.
OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError('지원하지 않는 식')


def calculate(text: str) -> str:
    text = text.replace('×', '*').replace('÷', '/')
    candidates = [c.strip() for c in re.findall(r'[0-9+\-*/().%\s]+', text) if re.search(r'\d', c)]
    if not candidates:
        return '계산할 식을 찾지 못했습니다. 예: 12*7+3'
    expr = max(candidates, key=len)
    if len(expr) > 200:
        return '식이 너무 깁니다(200자 이하).'
    try:
        value = _eval(ast.parse(expr, mode='eval').body)
    except ZeroDivisionError:
        return f'{expr} → 0으로 나눌 수 없습니다.'
    except (SyntaxError, ValueError):
        return f'{expr} → 계산할 수 없는 식입니다.'
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return f'{expr} = {value}'


class CalcExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = get_message_text(context.message)
        answer = calculate(text)
        print(f'[Calc] 받음: {text!r} -> {answer!r}')
        await event_queue.enqueue_event(new_text_message(answer))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


card = AgentCard(
    name='Calc Agent',
    description='문장 속 사칙연산 식을 계산하는 에이전트',
    version='1.0.0',
    default_input_modes=['text/plain'],
    default_output_modes=['text/plain'],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[
        AgentInterface(protocol_binding='JSONRPC', url=f'http://127.0.0.1:{PORT}', protocol_version='1.0')
    ],
    skills=[
        AgentSkill(
            id='calculate', name='Calculate', description='+, -, *, /, % 와 괄호로 된 식을 계산',
            # Coordinator가 이 태그와 요청 문장을 비교해 이 에이전트를 고른다.
            tags=['계산', 'calc', '더하기', '빼기', '곱하기', '나누기', '+', '*', '/', '×', '÷'],
            examples=['계산 12*7+3', '(100-25)/5'],
        )
    ],
)

handler = DefaultRequestHandler(agent_executor=CalcExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, '/')])

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=PORT)
