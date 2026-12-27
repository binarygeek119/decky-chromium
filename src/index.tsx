import { PanelSection, PanelSectionRow, ButtonItem, TextField, staticClasses } from "@decky/ui";
import { definePlugin, callable } from "@decky/api";
import { useState, useEffect } from "react";
import { FaChrome } from "react-icons/fa";

interface Tab {
  id: string;
  url: string;
  title: string;
}

type BackendResult<T = any> = { success: boolean; result?: T; error?: string } & T;

const getTabs = callable<[], BackendResult<{tabs: Tab[]}>>("get_tabs");
const createTab = callable<[url: string], BackendResult<{tab_id: string}>>("create_tab");
const navigate = callable<[tab_id: string, url: string], BackendResult>("navigate");
const goBack = callable<[tab_id: string], BackendResult>("go_back");
const goForward = callable<[tab_id: string], BackendResult>("go_forward");
const reloadPage = callable<[tab_id: string], BackendResult>("reload");
const closeTab = callable<[tab_id: string], BackendResult>("close_tab");
const setActiveTab = callable<[tab_id: string], BackendResult>("set_active_tab");

const ChromePanel = () => {
  const [tabs, setTabs] = useState<Tab[]>([]);
  const [activeTabId, setActiveTabId] = useState<string | null>(null);
  const [urlInput, setUrlInput] = useState("https://www.google.com");
  const [isLoading, setIsLoading] = useState(false);

  const loadTabs = async () => {
    try {
      const result: any = await getTabs();
      const payload = result?.result ?? result;
      if (payload?.tabs) {
        setTabs(payload.tabs);
        if (payload.tabs.length > 0 && !activeTabId) {
          setActiveTabId(payload.tabs[0].id);
        }
      }
    } catch (e) {
      console.error("[DeckyChrome] loadTabs failed", e);
    }
  };

  // Load tabs on mount
  useEffect(() => {
    loadTabs();
    const interval = setInterval(loadTabs, 2000);
    return () => clearInterval(interval);
  }, []);

  const handleCreateTab = async () => {
    setIsLoading(true);
    try {
      const result: any = await createTab(urlInput);
      const payload = result?.result ?? result;
      if (payload?.tab_id) {
        setActiveTabId(payload.tab_id);
        await loadTabs();
      }
    } catch (e) {
      console.error("[DeckyChrome] createTab failed", e);
    }
    setIsLoading(false);
  };

  const handleNavigate = async () => {
    if (!activeTabId) return;
    setIsLoading(true);
    try {
      await navigate(activeTabId, urlInput);
      await loadTabs();
    } catch (e) {
      console.error("[DeckyChrome] navigate failed", e);
    }
    setIsLoading(false);
  };

  const handleBack = async () => {
    if (!activeTabId) return;
    try { await goBack(activeTabId); } catch (e) { console.error(e); }
  };

  const handleForward = async () => {
    if (!activeTabId) return;
    try { await goForward(activeTabId); } catch (e) { console.error(e); }
  };

  const handleReload = async () => {
    if (!activeTabId) return;
    try { await reloadPage(activeTabId); } catch (e) { console.error(e); }
  };

  const handleCloseTab = async (tabId: string) => {
    try {
      await closeTab(tabId);
      if (activeTabId === tabId) setActiveTabId(null);
      await loadTabs();
    } catch (e) {
      console.error(e);
    }
  };

  const handleTabClick = async (tabId: string) => {
    setActiveTabId(tabId);
    try { await setActiveTab(tabId); } catch (e) { console.error(e); }
    const tab = tabs.find(t => t.id === tabId);
    if (tab) setUrlInput(tab.url);
  };

  const activeTab = tabs.find(t => t.id === activeTabId);

  return (
    <PanelSection title="Decky Chrome">
      <PanelSectionRow>
        <ButtonItem
          layout="below"
          onClick={() => {
            window.open(urlInput || "https://www.google.com", "_blank");
          }}
        >
          Open Browser Tab
        </ButtonItem>
      </PanelSectionRow>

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

export default definePlugin(() => {
  console.log("Decky Chrome plugin initializing");

  return {
    name: "Decky Chrome",
    titleView: <div className={staticClasses.Title}>Decky Chrome</div>,
    content: <ChromePanel />,
    icon: <FaChrome />,
    onDismount() {
      console.log("Decky Chrome unloading");
    },
  };
});
