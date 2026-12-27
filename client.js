// Client-side JavaScript that runs inside the browser tab
// This communicates with the Decky Chrome WebSocket server

(function() {
    'use strict';
    
    const WS_SERVER_PORT = 8080;
    const RECONNECT_DELAY = 1000;
    
    let ws = null;
    let tabId = null;
    let reconnectAttempts = 0;
    const MAX_RECONNECT_ATTEMPTS = 5;
    
    // Initialize when DOM is ready
    function init() {
        console.log('[DeckyChrome] Client script loaded');
        
        // Generate a unique tab ID
        tabId = 'tab_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        
        // Connect to WebSocket server
        connectWebSocket();
        
        // Set up page event listeners
        setupPageListeners();
    }
    
    function connectWebSocket() {
        if (reconnectAttempts >= MAX_RECONNECT_ATTEMPTS) {
            console.error('[DeckyChrome] Max reconnection attempts reached');
            return;
        }
        
        try {
            ws = new WebSocket(`ws://localhost:${WS_SERVER_PORT}`);
            
            ws.onopen = function() {
                console.log('[DeckyChrome] Connected to WebSocket server');
                reconnectAttempts = 0;
                
                // Register this tab
                ws.send(JSON.stringify({
                    type: 'register',
                    tab_id: tabId,
                    url: window.location.href,
                    title: document.title
                }));
            };
            
            ws.onmessage = function(event) {
                try {
                    const data = JSON.parse(event.data);
                    handleCDPCommand(data);
                } catch (e) {
                    console.error('[DeckyChrome] Error parsing message:', e);
                }
            };
            
            ws.onclose = function() {
                console.log('[DeckyChrome] WebSocket connection closed');
                scheduleReconnect();
            };
            
            ws.onerror = function(error) {
                console.error('[DeckyChrome] WebSocket error:', error);
            };
        } catch (e) {
            console.error('[DeckyChrome] Failed to connect to WebSocket:', e);
            scheduleReconnect();
        }
    }
    
    function scheduleReconnect() {
        if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
            reconnectAttempts++;
            console.log(`[DeckyChrome] Reconnecting in ${RECONNECT_DELAY}ms (attempt ${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})`);
            setTimeout(connectWebSocket, RECONNECT_DELAY);
        }
    }
    
    function handleCDPCommand(data) {
        if (!data || !data.method) {
            console.warn('[DeckyChrome] Invalid CDP command:', data);
            return;
        }
        
        console.log('[DeckyChrome] Handling CDP command:', data.method);
        
        switch (data.method) {
            case 'Page.navigate':
                if (data.params && data.params.url) {
                    // Handle special JavaScript URLs
                    if (data.params.url.startsWith('javascript:')) {
                        const jsCode = data.params.url.substring(11);
                        try {
                            eval(jsCode);
                            sendResponse(data.id, { result: 'success' });
                        } catch (e) {
                            sendResponse(data.id, { result: 'error', error: e.message });
                        }
                    } else {
                        window.location.href = data.params.url;
                        sendResponse(data.id, { result: 'success' });
                    }
                }
                break;
                
            case 'Page.reload':
                window.location.reload();
                sendResponse(data.id, { result: 'success' });
                break;
                
            case 'Page.goBack':
                window.history.back();
                sendResponse(data.id, { result: 'success' });
                break;
                
            case 'Page.goForward':
                window.history.forward();
                sendResponse(data.id, { result: 'success' });
                break;
                
            default:
                console.warn('[DeckyChrome] Unknown CDP method:', data.method);
                sendResponse(data.id, { result: 'error', error: 'Unknown method' });
        }
    }
    
    function sendResponse(id, result) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                id: id,
                result: result
            }));
        }
    }
    
    function sendEvent(eventName, data) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: 'event',
                event: eventName,
                tab_id: tabId,
                data: data
            }));
        }
    }
    
    function setupPageListeners() {
        // Listen for title changes
        let lastTitle = document.title;
        setInterval(() => {
            if (document.title !== lastTitle) {
                lastTitle = document.title;
                sendEvent('titleChanged', { title: document.title });
            }
        }, 500);
        
        // Listen for URL changes (SPA navigation)
        let lastUrl = window.location.href;
        setInterval(() => {
            if (window.location.href !== lastUrl) {
                lastUrl = window.location.href;
                sendEvent('urlChanged', { url: window.location.href });
            }
        }, 500);
        
        // Listen for page load
        window.addEventListener('load', () => {
            sendEvent('pageLoaded', { 
                url: window.location.href, 
                title: document.title 
            });
        });
        
        // Listen for before unload
        window.addEventListener('beforeunload', () => {
            sendEvent('pageUnloading', {});
        });
    }
    
    // Start initialization when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
