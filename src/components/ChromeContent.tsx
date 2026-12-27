import { VFC, useState, useEffect } from "react";
import { ChromeTabManager, ChromeTab } from "../classes/ChromeTabManager";

interface ChromeContentProps {
    tabManager: ChromeTabManager;
}

export const ChromeContent: VFC<ChromeContentProps> = ({ tabManager }) => {
    const [tabs, setTabs] = useState<ChromeTab[]>([]);
    const [activeTabId, setActiveTabId] = useState<string>('');
    const [url, setUrl] = useState<string>('https://www.google.com');

    useEffect(() => {
        // Initial load of tabs
        setTabs(tabManager.getAllTabs());
        const activeTab = tabManager.getActiveTab();
        if (activeTab) {
            setActiveTabId(activeTab.id);
            setUrl(activeTab.url);
        }

        // Set up interval to update UI
        const interval = setInterval(() => {
            setTabs([...tabManager.getAllTabs()]);
            const active = tabManager.getActiveTab();
            if (active) {
                setActiveTabId(active.id);
                setUrl(active.url);
            }
        }, 500);

        return () => clearInterval(interval);
    }, [tabManager]);

    const handleNewTab = () => {
        tabManager.createTab();
        setTabs(tabManager.getAllTabs());
    };

    const handleCloseTab = (id: string) => {
        tabManager.closeTab(id);
        setTabs(tabManager.getAllTabs());
        const active = tabManager.getActiveTab();
        if (active) {
            setActiveTabId(active.id);
        }
    };

    const handleTabClick = (id: string) => {
        tabManager.setActiveTab(id);
        setActiveTabId(id);
    };

    const handleNavigate = () => {
        if (url) {
            tabManager.navigateTo(url);
        }
    };

    const handleBack = () => {
        tabManager.goBack();
    };

    const handleForward = () => {
        tabManager.goForward();
    };

    const handleReload = () => {
        tabManager.reload();
    };

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
            {/* Tab Bar */}
            <div style={{ 
                display: 'flex', 
                gap: '4px', 
                padding: '8px', 
                background: '#1a1a1a',
                borderBottom: '1px solid #333',
                alignItems: 'center'
            }}>
                {tabs.map(tab => (
                    <div
                        key={tab.id}
                        onClick={() => handleTabClick(tab.id)}
                        style={{
                            padding: '8px 16px',
                            background: tab.id === activeTabId ? '#2a2a2a' : '#1a1a1a',
                            borderRadius: '4px 4px 0 0',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '8px',
                            border: tab.id === activeTabId ? '1px solid #444' : 'none',
                        }}
                    >
                        <span style={{ maxWidth: '150px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {tab.title || 'New Tab'}
                        </span>
                        <button
                            onClick={(e) => {
                                e.stopPropagation();
                                handleCloseTab(tab.id);
                            }}
                            style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#999',
                                cursor: 'pointer',
                                padding: '0 4px',
                                fontSize: '16px',
                            }}
                        >
                            ×
                        </button>
                    </div>
                ))}
                <button
                    onClick={handleNewTab}
                    style={{
                        padding: '8px 16px',
                        background: 'transparent',
                        border: '1px dashed #444',
                        borderRadius: '4px',
                        cursor: 'pointer',
                        color: '#999',
                    }}
                >
                    +
                </button>
            </div>

            {/* URL Bar */}
            <div style={{ 
                display: 'flex', 
                gap: '8px', 
                padding: '8px', 
                background: '#2a2a2a',
                borderBottom: '1px solid #333'
            }}>
                <button onClick={handleBack} style={{ padding: '8px 12px', background: '#3a3a3a', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}>
                    ←
                </button>
                <button onClick={handleForward} style={{ padding: '8px 12px', background: '#3a3a3a', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}>
                    →
                </button>
                <button onClick={handleReload} style={{ padding: '8px 12px', background: '#3a3a3a', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}>
                    ⟳
                </button>
                <input
                    type="text"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleNavigate()}
                    style={{
                        flex: 1,
                        padding: '8px 12px',
                        background: '#3a3a3a',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#fff',
                    }}
                    placeholder="Enter URL..."
                />
                <button
                    onClick={handleNavigate}
                    style={{ padding: '8px 16px', background: '#0066cc', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}
                >
                    Go
                </button>
            </div>

            {/* Browser Content Placeholder */}
            <div style={{ 
                flex: 1, 
                background: '#000',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#666'
            }}>
                <div style={{ textAlign: 'center' }}>
                    <h2>Browser Content</h2>
                    <p>The Steam CEF browser view will render here.</p>
                    <p style={{ fontSize: '12px', marginTop: '16px' }}>
                        Active Tab: {activeTabId}<br />
                        Total Tabs: {tabs.length}
                    </p>
                </div>
            </div>
        </div>
    );
};
