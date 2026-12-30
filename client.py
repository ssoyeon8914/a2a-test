"""사용자 역할 클라이언트: Coordinator에 메시지를 보내고 진행 상황(스트리밍)을 출력한다.

사용법: .venv/bin/python client.py "보낼 문장"
"""

import asyncio
import sys

import httpx

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_stream_response_text, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState

COORDINATOR_URL = 'http://127.0.0.1:9000'


async def main(text: str) -> None:
    async with httpx.AsyncClient() as http:
        card = await A2ACardResolver(httpx_client=http, base_url=COORDINATOR_URL).get_agent_card()
    print(f'1) 카드 조회: {card.name} / 스킬: {[s.name for s in card.skills]}')

    client = await create_client(agent=card, client_config=ClientConfig(streaming=True))
    print(f'2) 전송: {text!r}\n3) 수신 이벤트:')
    try:
        req = SendMessageRequest(message=new_text_message(text, role=Role.ROLE_USER))
        async for r in client.send_message(req):
            kind = r.WhichOneof('payload')
            extra = ''
            if kind == 'status_update':
                extra = TaskState.Name(r.status_update.status.state)
            elif kind == 'task':
                extra = TaskState.Name(r.task.status.state)
            print(f'   - {kind:<16} {extra:<22} {get_stream_response_text(r)}')
    finally:
        await client.close()


if __name__ == '__main__':
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else '안녕하세요, A2A 테스트입니다'))
