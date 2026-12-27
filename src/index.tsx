import { definePlugin, ServerAPI, staticClasses, PanelSection, PanelSectionRow, ButtonItem, TextField, Router } from "decky-frontend-lib";
import { useState, useEffect, VFC } from "react";
import { FaChrome } from "react-icons/fa";

interface Tab {
  id: string;
  url: string;
  title: string;
}

const ChromePanel: VFC<{serverApi: ServerAPI}> = ({serverApi}) => {
  const [tabs, setTabs] = useState<Tab[]>([]);
  const [activeTabId, setActiveTabId] = useState<string | null>(null);
  const [urlInput, setUrlInput] = useState("https://www.google.com");
  const [isLoading, setIsLoading] = useState(false);

  const callBackend = async (method: string, args: any = {}) => {
    try {
      const result = await serverApi.callPluginMethod(method, args);
      return result;
    } catch (e) {
      console.error(`[DeckyChrome] Backend call failed: ${method}`, e);
      return { success: false, error: String(e) };
    }
  };

  // Load tabs on mount
  useEffect(() => {
    loadTabs();
    
    // Poll for tab updates
    const interval = setInterval(loadTabs, 2000);
    return () => clearInterval(interval);
  }, []);

  const loadTabs = async () => {
    const result = await callBackend('get_tabs');
    if (result.success && result.result && result.result.tabs) {
      setTabs(result.result.tabs);
      if (result.result.tabs.length > 0 && !activeTabId) {
        setActiveTabId(result.result.tabs[0].id);
      }
    }
  };

  const handleCreateTab = async () => {
    setIsLoading(true);
    const result = await callBackend('create_tab', { url: urlInput });
    if (result.success && result.result && result.result.tab_id) {
      setActiveTabId(result.result.tab_id);
      await loadTabs();
    }
    setIsLoading(false);
  };

  const handleNavigate = async () => {
    if (!activeTabId) return;
    
    setIsLoading(true);
    const result = await callBackend('navigate', { 
      tab_id: activeTabId, 
      url: urlInput 
    });
    if (result.success) {
      await loadTabs();
    }
    setIsLoading(false);
  };

  const handleBack = async () => {
    if (!activeTabId) return;
    await callBackend('go_back', { tab_id: activeTabId });
  };

  const handleForward = async () => {
    if (!activeTabId) return;
    await callBackend('go_forward', { tab_id: activeTabId });
  };

  const handleReload = async () => {
    if (!activeTabId) return;
    await callBackend('reload', { tab_id: activeTabId });
  };

  const handleCloseTab = async (tabId: string) => {
    const result = await callBackend('close_tab', { tab_id: tabId });
    if (result.success) {
      if (activeTabId === tabId) {
        setActiveTabId(null);
      }
      await loadTabs();
    }
  };

  const handleTabClick = async (tabId: string) => {
    setActiveTabId(tabId);
    await callBackend('set_active_tab', { tab_id: tabId });
    
    // Update URL input
    const tab = tabs.find(t => t.id === tabId);
    if (tab) {
      setUrlInput(tab.url);
    }
  };

  const activeTab = tabs.find(t => t.id === activeTabId);

  return (
    <PanelSection title="Decky Chrome">
      <PanelSectionRow>
        <div style={{ padding: "8px 0" }}>
          <div style={{ 
            display: "flex", 
            gap: "4px", 
            marginBottom: "8px",
            overflow: "hidden"
          }}>
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => handleTabClick(tab.id)}
                style={{
                  padding: "4px 8px",
                  background: tab.id === activeTabId ? "#3a3a3a" : "#2a2a2a",
                  border: "none",
                  borderRadius: "4px",
                  color: "#fff",
                  cursor: "pointer",
                  fontSize: "12px",
                  maxWidth: "120px",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap"
                }}
              >
                {tab.title || "New Tab"}
              </button>
            ))}
            <button
              onClick={handleCreateTab}
              disabled={isLoading}
              style={{
                padding: "4px 8px",
                background: "#2a2a2a",
                border: "none",
                borderRadius: "4px",
                color: "#fff",
                cursor: "pointer",
                fontSize: "12px"
              }}
            >
              +
            </button>
          </div>
        </div>
      </PanelSectionRow>

      <PanelSectionRow>
        <div style={{ display: "flex", gap: "4px" }}>
          <button
            onClick={handleBack}
            disabled={!activeTab || isLoading}
            style={{
              padding: "4px 8px",
              background: "#2a2a2a",
              border: "none",
              borderRadius: "4px",
              color: "#fff",
              cursor: "pointer"
            }}
          >
            ←
          </button>
          <button
            onClick={handleForward}
            disabled={!activeTab || isLoading}
            style={{
              padding: "4px 8px",
              background: "#2a2a2a",
              border: "none",
              borderRadius: "4px",
              color: "#fff",
              cursor: "pointer"
            }}
          >
            →
          </button>
          <button
            onClick={handleReload}
            disabled={!activeTab || isLoading}
            style={{
              padding: "4px 8px",
              background: "#2a2a2a",
              border: "none",
              borderRadius: "4px",
              color: "#fff",
              cursor: "pointer"
            }}
          >
            ⟳
          </button>
        </div>
      </PanelSectionRow>

      <PanelSectionRow>
        <TextField
          label="URL"
          value={urlInput}
          onChange={(e) => setUrlInput(e.target.value)}
          onSubmit={handleNavigate}
          disabled={!activeTab || isLoading}
        />
      </PanelSectionRow>

      {activeTab && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#999" }}>
            <div>Tab ID: {activeTab.id}</div>
            <div>URL: {activeTab.url}</div>
            <div>Title: {activeTab.title}</div>
          </div>
        </PanelSectionRow>
      )}

      {activeTab && (
        <PanelSectionRow>
          <button
            onClick={() => handleCloseTab(activeTab.id)}
            disabled={isLoading}
            style={{
              padding: "8px 16px",
              background: "#5a2a2a",
              border: "none",
              borderRadius: "4px",
              color: "#fff",
              cursor: "pointer",
              width: "100%"
            }}
          >
            Close Tab
          </button>
        </PanelSectionRow>
      )}
    </PanelSection>
  );
};

// Browser view component for the sidebar
const BrowserView: VFC = () => {
  return (
    <div style={{ 
      width: "100%", 
      height: "100%", 
      display: "flex", 
      alignItems: "center", 
      justifyContent: "center",
      background: "#1a1a1a",
      color: "#fff"
    }}>
      <div style={{ textAlign: "center" }}>
        <h2>Decky Chrome Browser</h2>
        <p>Browser content will appear here</p>
        <p style={{ fontSize: "12px", color: "#999", marginTop: "20px" }}>
          Note: Full browser view integration requires additional Steam UI patching
        </p>
      </div>
    </div>
  );
};

export default definePlugin((serverApi: ServerAPI) => {
  console.log("Decky Chrome plugin initializing");

  // Add route for browser view in sidebar
  const routePath = "/decky-chrome";
  
  // Register the route with Steam's router
  Router.WindowStore?.GamepadUIMainWindowInstance?.BrowserWindow?.addRoute(routePath, () => <BrowserView />);

  return {
    name: "Decky Chrome",
    titleView: <div className={staticClasses.Title}>Decky Chrome</div>,
    content: <ChromePanel serverApi={serverApi} />,
    icon: <FaChrome />,
    onDismount() {
      console.log("Decky Chrome unloading");
      // Remove route when plugin unloads
      Router.WindowStore?.GamepadUIMainWindowInstance?.BrowserWindow?.removeRoute(routePath);
    },
  };
});
