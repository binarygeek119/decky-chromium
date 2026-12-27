from pathlib import Path
from asyncio import sleep
from .cdp import Tab, get_tab, get_tab_lambda


async def create_chromium_tab(home_url: str = "https://www.google.com"):
    # Wait for SharedJSContext
    while True:
        try:
            tab = await get_tab("SharedJSContext")
            break
        except Exception:
            await sleep(0.1)

    await tab.open_websocket()

    js = r"""
                    if (window.CHROMIUM_TAB !== undefined) {
                        try { window.CHROMIUM_TAB.m_browserView.SetVisible(false); } catch(e) {}
                        try { window.CHROMIUM_TAB.Destroy(); } catch(e) {}
                        window.CHROMIUM_TAB = undefined;
                    }
                    window.CHROMIUM_TAB = window.DFL.Router.WindowStore.GamepadUIMainWindowInstance.CreateBrowserView("chromium");
                    window.CHROMIUM_TAB.WIDTH = window.outerWidth || 1280;
                    window.CHROMIUM_TAB.HEIGHT = window.outerHeight || 800;
                    window.CHROMIUM_TAB.TOP_OFFSET = 56;
                    window.CHROMIUM_TAB.m_browserView.SetBounds(0, window.CHROMIUM_TAB.TOP_OFFSET, window.CHROMIUM_TAB.WIDTH, window.CHROMIUM_TAB.HEIGHT - window.CHROMIUM_TAB.TOP_OFFSET);
                    window.CHROMIUM_TAB.m_browserView.LoadURL("data:text/plain,to_be_chromium");
                    DFL.Router.WindowStore.GamepadUIMainWindowInstance.m_VirtualKeyboardManager.IsShowingVirtualKeyboard.m_callbacks.m_vecCallbacks.push((e) => {
                        if (!e) {
                            const bounds = window.CHROMIUM_TAB.m_browserView.GetBounds();
                            if (bounds.height != window.CHROMIUM_TAB.HEIGHT) {
                                window.CHROMIUM_TAB.TOP_OFFSET = 56;
                    window.CHROMIUM_TAB.m_browserView.SetBounds(0, window.CHROMIUM_TAB.TOP_OFFSET, window.CHROMIUM_TAB.WIDTH, window.CHROMIUM_TAB.HEIGHT - window.CHROMIUM_TAB.TOP_OFFSET);
                            }
                        }
                        else {
                            const bounds = window.CHROMIUM_TAB.m_browserView.GetBounds();
                            if (bounds.height != window.CHROMIUM_TAB.HEIGHT * 0.6) {
                                const top = window.CHROMIUM_TAB.TOP_OFFSET || 0;
                                window.CHROMIUM_TAB.m_browserView.SetBounds(0, top, window.CHROMIUM_TAB.WIDTH, (window.CHROMIUM_TAB.HEIGHT - top) * 0.6);
                            }
                        }
                    });
    """
    await tab.evaluate(js)
    await sleep(2)

    chromium_tab = await get_tab_lambda(lambda t: t.url == "data:text/plain,to_be_chromium")
    await tab.close_websocket()
    return chromium_tab


async def setup_chromium_tab(tab: Tab):
    await tab.open_websocket()
    await tab._send_devtools_cmd({"method": "Page.enable"}, False)


async def boot_chromium(tab: Tab, home_url: str = "https://www.google.com"):
    await tab._send_devtools_cmd({
        "method": "Page.navigate",
        "params": {"url": home_url, "transitionType": "address_bar"}
    }, False)
