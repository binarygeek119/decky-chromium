import asyncio
import json
import os
import sys

# Add py_modules to path for websockets and aiohttp
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'py_modules'))

import decky
from settings import SettingsManager

# Try to import websockets
try:
    import websockets
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    decky.logger.warning("websockets module not available - CDP communication disabled")

# Try to import aiohttp
try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    decky.logger.warning("aiohttp module not available - HTTP requests disabled")

class ChromeDevToolsProtocol:
    """Manages CDP connections to Steam's CEF browser instances"""
    
    def __init__(self):
        self.tabs: Dict[str, dict] = {}
        self.target_ids: Dict[str, str] = {}  # Maps our tab IDs to CDP target IDs
        self.ws_connections: Dict[str, any] = {}
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
        self.cef_port = 8080  # Steam's CEF debugging port
    
    async def _get_cdp_targets(self) -> list:
        """Get list of available CDP targets from Steam's CEF"""
        try:
            # First get the browser WebSocket URL
            async with websockets.connect("ws://127.0.0.1:8080/json/version") as ws:
                response = await ws.recv()
                version_data = json.loads(response)
                browser_ws_url = version_data.get("webSocketDebuggerUrl")
            
            if not browser_ws_url:
                decky.logger.error("No webSocketDebuggerUrl found in CEF version response")
                return []
            
            # Connect to the browser and get targets
            async with websockets.connect(browser_ws_url) as ws:
                await ws.send(json.dumps({"id": 1, "method": "Target.getTargets"}))
                response = await ws.recv()
                data = json.loads(response)
                return data.get("result", {}).get("targetInfos", [])
        except Exception as e:
            decky.logger.error(f"Failed to get CDP targets: {e}")
            return []
    
    async def create_tab(self, url: str = "https://www.google.com") -> Optional[str]:
        """Create a new browser tab via CDP"""
        try:
            # First get the browser WebSocket URL
            async with websockets.connect("ws://127.0.0.1:8080/json/version") as ws:
                response = await ws.recv()
                version_data = json.loads(response)
                browser_ws_url = version_data.get("webSocketDebuggerUrl")
            
            if not browser_ws_url:
                decky.logger.error("No webSocketDebuggerUrl found in CEF version response")
                return None
            
            # Connect to the browser and create a new target
            async with websockets.connect(browser_ws_url) as ws:
                create_cmd = {
                    "id": 1,
                    "method": "Target.createTarget",
                    "params": {"url": url}
                }
                await ws.send(json.dumps(create_cmd))
                response = await ws.recv()
                data = json.loads(response)
                
                if "result" in data and "targetId" in data["result"]:
                    target_id = data["result"]["targetId"]
                    tab_id = f"chrome-tab-{len(self.tabs) + 1}"
                    
                    # Store tab info
                    self.tabs[tab_id] = {
                        "id": tab_id,
                        "target_id": target_id,
                        "url": url,
                        "title": "New Tab",
                        "ws_url": None
                    }
                    self.target_ids[tab_id] = target_id
                    
                    decky.logger.info(f"Created new Chrome tab: {tab_id} (target: {target_id}) with URL: {url}")
                    return tab_id
                else:
                    decky.logger.error(f"Failed to create target: {data}")
                    return None
        except Exception as e:
            decky.logger.error(f"Failed to create tab: {e}")
            return None
    
    async def navigate(self, tab_id: str, url: str) -> bool:
        """Navigate a tab to a new URL"""
        if tab_id not in self.tabs:
            decky.logger.error(f"Tab {tab_id} not found")
            return False
        
        try:
            target_id = self.target_ids[tab_id]
            
            # Connect to the specific target
            target_ws_url = f"ws://127.0.0.1:{self.cef_port}/devtools/page/{target_id}"
            
            async with websockets.connect(target_ws_url) as ws:
                navigate_cmd = {
                    "id": 1,
                    "method": "Page.navigate",
                    "params": {"url": url}
                }
                await ws.send(json.dumps(navigate_cmd))
                response = await ws.recv()
                
                self.tabs[tab_id]["url"] = url
                decky.logger.info(f"Navigated tab {tab_id} to {url}")
                return True
        except Exception as e:
            decky.logger.error(f"Failed to navigate: {e}")
            return False
    
    async def go_back(self, tab_id: str) -> bool:
        """Go back in browser history"""
        if tab_id not in self.tabs:
            return False
        
        try:
            target_id = self.target_ids[tab_id]
            target_ws_url = f"ws://127.0.0.1:{self.cef_port}/devtools/page/{target_id}"
            
            async with websockets.connect(target_ws_url) as ws:
                cmd = {"id": 1, "method": "Page.navigate", "params": {"url": "javascript:history.back()"}}
                await ws.send(json.dumps(cmd))
                await ws.recv()
            return True
        except Exception as e:
            decky.logger.error(f"Failed to go back: {e}")
            return False
    
    async def go_forward(self, tab_id: str) -> bool:
        """Go forward in browser history"""
        if tab_id not in self.tabs:
            return False
        
        try:
            target_id = self.target_ids[tab_id]
            target_ws_url = f"ws://127.0.0.1:{self.cef_port}/devtools/page/{target_id}"
            
            async with websockets.connect(target_ws_url) as ws:
                cmd = {"id": 1, "method": "Page.navigate", "params": {"url": "javascript:history.forward()"}}
                await ws.send(json.dumps(cmd))
                await ws.recv()
            return True
        except Exception as e:
            decky.logger.error(f"Failed to go forward: {e}")
            return False
    
    async def reload(self, tab_id: str) -> bool:
        """Reload the current page"""
        if tab_id not in self.tabs:
            return False
        
        try:
            target_id = self.target_ids[tab_id]
            target_ws_url = f"ws://127.0.0.1:{self.cef_port}/devtools/page/{target_id}"
            
            async with websockets.connect(target_ws_url) as ws:
                cmd = {"id": 1, "method": "Page.reload"}
                await ws.send(json.dumps(cmd))
                await ws.recv()
            return True
        except Exception as e:
            decky.logger.error(f"Failed to reload: {e}")
            return False
    
    async def close_tab(self, tab_id: str) -> bool:
        """Close a browser tab via CDP"""
        if tab_id not in self.tabs:
            return False
        
        try:
            target_id = self.target_ids[tab_id]
            
            # First get the browser WebSocket URL
            async with websockets.connect("ws://127.0.0.1:8080/json/version") as ws:
                response = await ws.recv()
                version_data = json.loads(response)
                browser_ws_url = version_data.get("webSocketDebuggerUrl")
            
            if not browser_ws_url:
                decky.logger.error("No webSocketDebuggerUrl found in CEF version response")
                return False
            
            # Close the target via CDP
            async with websockets.connect(browser_ws_url) as ws:
                cmd = {
                    "id": 1,
                    "method": "Target.closeTarget",
                    "params": {"targetId": target_id}
                }
                await ws.send(json.dumps(cmd))
                await ws.recv()
            
            # Clean up our tracking
            del self.tabs[tab_id]
            del self.target_ids[tab_id]
            if tab_id in self.ws_connections:
                del self.ws_connections[tab_id]
            
            decky.logger.info(f"Closed tab {tab_id}")
            return True
        except Exception as e:
            decky.logger.error(f"Failed to close tab: {e}")
            return False
    
    async def get_tabs(self) -> list:
        """Get list of all open tabs"""
        return list(self.tabs.values())
    
    async def get_active_tab(self) -> Optional[dict]:
        """Get the currently active tab"""
        active_id = await self.settings.get("active_tab")
        if active_id and active_id in self.tabs:
            return self.tabs[active_id]
        elif self.tabs:
            return list(self.tabs.values())[0]
        return None
    
    async def set_active_tab(self, tab_id: str) -> bool:
        """Set the active tab"""
        if tab_id not in self.tabs:
            return False
        self.settings.setSetting("active_tab", tab_id)
        return True

class Plugin:
    def __init__(self):
        self.cdp = ChromeDevToolsProtocol()
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
    
    async def _main(self):
        """Called when plugin is loaded"""
        decky.logger.info("Decky Chrome plugin starting...")
        
        if not WEBSOCKETS_AVAILABLE:
            decky.logger.error("websockets module not available - plugin will not work")
            return
        
        # Test connection to Steam's CEF
        if not AIOHTTP_AVAILABLE:
            decky.logger.error("aiohttp module not available - cannot connect to CEF")
            return
        
        try:
            # First get the browser WebSocket URL via HTTP
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://127.0.0.1:{self.cdp.cef_port}/json/version") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        browser_ws_url = data.get('webSocketDebuggerUrl')
                        decky.logger.info(f"Successfully connected to Steam CEF on port {self.cdp.cef_port}")
                        decky.logger.info(f"Browser WebSocket URL: {browser_ws_url}")
                    else:
                        decky.logger.error(f"Failed to get CEF version: HTTP {resp.status}")
        except Exception as e:
            decky.logger.error(f"Failed to connect to Steam CEF on port {self.cdp.cef_port}: {e}")
            decky.logger.info("Make sure 'Allow Remote CEF Debugging' is enabled in Steam settings")
        
        decky.logger.info("Decky Chrome plugin initialized successfully")
    
    async def _unload(self):
        """Called when plugin is unloaded"""
        decky.logger.info("Unloading Decky Chrome plugin...")
        
        # Close all tabs
        for tab_id in list(self.cdp.tabs.keys()):
            await self.cdp.close_tab(tab_id)
        
        decky.logger.info("Decky Chrome plugin unloaded")
    
    # Frontend API methods
    async def create_tab(self, url: str = "https://www.google.com") -> dict:
        """Create a new browser tab"""
        tab_id = await self.cdp.create_tab(url)
        if tab_id:
            return {"success": True, "tab_id": tab_id}
        return {"success": False, "error": "Failed to create tab"}
    
    async def navigate(self, tab_id: str, url: str) -> dict:
        """Navigate to a URL"""
        success = await self.cdp.navigate(tab_id, url)
        return {"success": success}
    
    async def go_back(self, tab_id: str) -> dict:
        """Go back"""
        success = await self.cdp.go_back(tab_id)
        return {"success": success}
    
    async def go_forward(self, tab_id: str) -> dict:
        """Go forward"""
        success = await self.cdp.go_forward(tab_id)
        return {"success": success}
    
    async def reload(self, tab_id: str) -> dict:
        """Reload page"""
        success = await self.cdp.reload(tab_id)
        return {"success": success}
    
    async def close_tab(self, tab_id: str) -> dict:
        """Close a tab"""
        success = await self.cdp.close_tab(tab_id)
        return {"success": success}
    
    async def get_tabs(self) -> dict:
        """Get all tabs"""
        tabs = await self.cdp.get_tabs()
        return {"success": True, "tabs": tabs}
    
    async def get_active_tab(self) -> dict:
        """Get active tab"""
        tab = await self.cdp.get_active_tab()
        return {"success": True, "tab": tab}
    
    async def set_active_tab(self, tab_id: str) -> dict:
        """Set active tab"""
        success = await self.cdp.set_active_tab(tab_id)
        return {"success": success}
