# Based on SteamDeckHomebrew injector / Deckcord tab_utils
from asyncio import sleep
from typing import List
from aiohttp import ClientSession
from aiohttp.client_exceptions import ClientConnectorError, ClientOSError
from asyncio.exceptions import TimeoutError

BASE_ADDRESS = "http://127.0.0.1:8080"


class Tab:
    cmd_id = 0

    def __init__(self, res) -> None:
        self.title = res.get("title")
        self.id = res.get("id")
        self.url = res.get("url")
        self.ws_url = res.get("webSocketDebuggerUrl")
        self.websocket = None
        self.client = None

    async def open_websocket(self):
        self.client = ClientSession()
        self.websocket = await self.client.ws_connect(self.ws_url)

    async def close_websocket(self):
        if self.websocket:
            await self.websocket.close()
        if self.client:
            await self.client.close()

    async def listen_for_message(self):
        async for message in self.websocket:
            data = message.json()
            yield data
        await self.close_websocket()

    async def _send_devtools_cmd(self, dc, receive=True):
        if self.websocket:
            self.cmd_id += 1
            dc["id"] = self.cmd_id
            await self.websocket.send_json(dc)
            if receive:
                async for msg in self.listen_for_message():
                    if "id" in msg and msg["id"] == dc["id"]:
                        return msg
            return None
        raise RuntimeError("Websocket not opened")

    async def evaluate(self, js, wait=False):
        return await self._send_devtools_cmd({
            "method": "Runtime.evaluate",
            "params": {"expression": js, "awaitPromise": True}
        }, wait)

    async def close(self, manage_socket=True):
        try:
            if manage_socket:
                await self.open_websocket()
            res = await self._send_devtools_cmd({"method": "Page.close"}, False)
        finally:
            if manage_socket:
                await self.close_websocket()
        return res


async def get_tabs() -> List[Tab]:
    res = {}
    while True:
        try:
            async with ClientSession() as web:
                res = await web.get(f"{BASE_ADDRESS}/json", timeout=3)
        except (ClientConnectorError, ClientOSError, TimeoutError):
            await sleep(1)
        else:
            break
    if res.status == 200:
        r = await res.json()
        return [Tab(i) for i in r]
    raise Exception(f"/json did not return 200. {await res.text()}")


async def get_tab(tab_name) -> Tab:
    tabs = await get_tabs()
    tab = next((i for i in tabs if i.title == tab_name), None)
    if not tab:
        raise ValueError(f"Tab {tab_name} not found")
    return tab


async def get_tab_lambda(test) -> Tab:
    tabs = await get_tabs()
    tab = next((i for i in tabs if test(i)), None)
    if not tab:
        raise ValueError("Tab not found by lambda")
    return tab
