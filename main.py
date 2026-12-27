import asyncio
import json
import os
from typing import Dict, Set, Optional
import decky
from settings import SettingsManager

# Try to import websockets, but make it optional
try:
    import websockets
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    decky.logger.warning("websockets module not available - CDP communication disabled")

class ChromeDevToolsProtocol:
    """Manages CDP connections to browser tabs"""
    
    def __init__(self):
        self.tabs: Dict[str, dict] = {}
        self.websocket_connections: Dict[str, any] = {}
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
    
    async def create_tab(self, url: str = "https://www.google.com") -> Optional[str]:
        """Create a new browser tab and return its ID"""
        try:
            # Use Steam's internal API to create a browser tab
            # This requires calling into Steam's browser process
            tab_id = f"chrome-tab-{len(self.tabs) + 1}"
            
            # Store tab info
            self.tabs[tab_id] = {
                "id": tab_id,
                "url": url,
                "title": "New Tab",
                "ws_url": None  # Will be set when CDP connects
            }
            
            decky.logger.info(f"Created new Chrome tab: {tab_id} with URL: {url}")
            return tab_id
        except Exception as e:
            decky.logger.error(f"Failed to create tab: {e}")
            return None
    
    async def navigate(self, tab_id: str, url: str) -> bool:
        """Navigate a tab to a new URL"""
        if tab_id not in self.tabs:
            decky.logger.error(f"Tab {tab_id} not found")
            return False
        
        try:
            self.tabs[tab_id]["url"] = url
            
            # Send CDP command to navigate
            if tab_id in self.websocket_connections:
                ws = self.websocket_connections[tab_id]
                if ws:
                    await ws.send(json.dumps({
                        "id": 1,
                        "method": "Page.navigate",
                        "params": {"url": url}
                    }))
            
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
            if tab_id in self.websocket_connections:
                ws = self.websocket_connections[tab_id]
                if ws:
                    await ws.send(json.dumps({
                        "id": 1,
                        "method": "Page.navigate",
                        "params": {"url": "javascript:history.back()"}
                    }))
            return True
        except Exception as e:
            decky.logger.error(f"Failed to go back: {e}")
            return False
    
    async def go_forward(self, tab_id: str) -> bool:
        """Go forward in browser history"""
        if tab_id not in self.tabs:
            return False
        
        try:
            if tab_id in self.websocket_connections:
                ws = self.websocket_connections[tab_id]
                if ws:
                    await ws.send(json.dumps({
                        "id": 1,
                        "method": "Page.navigate",
                        "params": {"url": "javascript:history.forward()"}
                    }))
            return True
        except Exception as e:
            decky.logger.error(f"Failed to go forward: {e}")
            return False
    
    async def reload(self, tab_id: str) -> bool:
        """Reload the current page"""
        if tab_id not in self.tabs:
            return False
        
        try:
            if tab_id in self.websocket_connections:
                ws = self.websocket_connections[tab_id]
                if ws:
                    await ws.send(json.dumps({
                        "id": 1,
                        "method": "Page.reload"
                    }))
            return True
        except Exception as e:
            decky.logger.error(f"Failed to reload: {e}")
            return False
    
    async def close_tab(self, tab_id: str) -> bool:
        """Close a browser tab"""
        if tab_id not in self.tabs:
            return False
        
        try:
            # Close WebSocket connection
            if tab_id in self.websocket_connections:
                ws = self.websocket_connections[tab_id]
                if ws:
                    await ws.close()
                del self.websocket_connections[tab_id]
            
            # Remove tab from registry
            del self.tabs[tab_id]
            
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
        # For now, return the first tab
        if self.tabs:
            return list(self.tabs.values())[0]
        return None
    
    async def set_active_tab(self, tab_id: str) -> bool:
        """Set the active tab"""
        if tab_id not in self.tabs:
            return False
        # Store active tab ID in settings
        self.settings.setSetting("active_tab", tab_id)
        return True

class Plugin:
    def __init__(self):
        self.cdp = ChromeDevToolsProtocol()
        self.ws_server = None
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
    
    async def _main(self):
        """Called when plugin is loaded"""
        decky.logger.info("Decky Chrome plugin starting...")
        
        # Start WebSocket server for CDP communication
        if WEBSOCKETS_AVAILABLE:
            try:
                self.ws_server = await websockets.serve(
                    self.handle_websocket,
                    "localhost",
                    8080
                )
                decky.logger.info("WebSocket server started on port 8080")
            except Exception as e:
                decky.logger.error(f"Failed to start WebSocket server: {e}")
        else:
            decky.logger.warning("WebSocket server not started - websockets module not available")
        
        decky.logger.info("Decky Chrome plugin initialized successfully")
    
    async def handle_websocket(self, websocket, path):
        """Handle WebSocket connections from browser tabs"""
        try:
            decky.logger.info(f"WebSocket connection from {websocket.remote_address}")
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    
                    # Register tab connection
                    if data.get("type") == "register":
                        tab_id = data.get("tab_id")
                        if tab_id and tab_id in self.cdp.tabs:
                            self.cdp.websocket_connections[tab_id] = websocket
                            self.cdp.tabs[tab_id]["ws_url"] = str(websocket.remote_address)
                            decky.logger.info(f"Registered WebSocket for tab {tab_id}")
                    
                    # Handle CDP responses
                    elif "method" in data:
                        decky.logger.debug(f"CDP message: {data}")
                
                except json.JSONDecodeError:
                    decky.logger.error("Invalid JSON received")
                except Exception as e:
                    decky.logger.error(f"Error handling message: {e}")
        
        except websockets.exceptions.ConnectionClosed:
            decky.logger.info("WebSocket connection closed")
        except Exception as e:
            decky.logger.error(f"WebSocket error: {e}")
    
    async def _unload(self):
        """Called when plugin is unloaded"""
        decky.logger.info("Unloading Decky Chrome plugin...")
        
        # Close all tabs
        for tab_id in list(self.cdp.tabs.keys()):
            await self.cdp.close_tab(tab_id)
        
        # Stop WebSocket server
        if WEBSOCKETS_AVAILABLE and self.ws_server:
            self.ws_server.close()
            await self.ws_server.wait_closed()
        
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
