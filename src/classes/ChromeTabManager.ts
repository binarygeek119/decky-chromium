import { windowRouter, defaultUrl } from "../init";

export interface ChromeTab {
    id: string;
    title: string;
    url: string;
    browser: any;
}

export class ChromeTabManager {
    private tabs: ChromeTab[] = [];
    private activeTabId: string = '';
    private tabCounter: number = 0;

    constructor() {
        this.createTab(defaultUrl);
    }

    createTab(url: string = defaultUrl): ChromeTab {
        this.tabCounter++;
        const id = `tab-${this.tabCounter}`;
        
        // Create a browser view using Steam's CEF
        const browser = windowRouter?.CreateBrowserView('DeckyChrome');
        
        if (browser) {
            browser.LoadURL(url);
            
            const tab: ChromeTab = {
                id,
                title: 'New Tab',
                url,
                browser,
            };
            
            // Listen for title changes
            browser.m_browserView.on('set-title', (title: string) => {
                tab.title = title;
            });
            
            this.tabs.push(tab);
            this.activeTabId = id;
            
            return tab;
        }
        
        throw new Error('Failed to create browser view');
    }

    closeTab(id: string) {
        const index = this.tabs.findIndex(t => t.id === id);
        if (index === -1) return;
        
        const tab = this.tabs[index];
        tab.browser.m_browserView.SetFocus(false);
        setTimeout(() => tab.browser.Destroy(), 200);
        
        this.tabs.splice(index, 1);
        
        // If we closed the active tab, switch to another one
        if (this.activeTabId === id) {
            if (this.tabs.length > 0) {
                this.activeTabId = this.tabs[Math.max(0, index - 1)].id;
            } else {
                this.createTab();
            }
        }
    }

    setActiveTab(id: string) {
        const tab = this.tabs.find(t => t.id === id);
        if (tab) {
            this.activeTabId = id;
            tab.browser.m_browserView.SetFocus(true);
        }
    }

    getActiveTab(): ChromeTab | undefined {
        return this.tabs.find(t => t.id === this.activeTabId);
    }

    getAllTabs(): ChromeTab[] {
        return this.tabs;
    }

    navigateTo(url: string) {
        const tab = this.getActiveTab();
        if (tab) {
            tab.browser.LoadURL(url);
        }
    }

    goBack() {
        const tab = this.getActiveTab();
        if (tab) {
            tab.browser.m_browserView.GoBack();
        }
    }

    goForward() {
        const tab = this.getActiveTab();
        if (tab) {
            tab.browser.m_browserView.GoForward();
        }
    }

    reload() {
        const tab = this.getActiveTab();
        if (tab) {
            tab.browser.LoadURL(tab.url);
        }
    }

    closeAllTabs() {
        for (const tab of this.tabs) {
            tab.browser.m_browserView.SetFocus(false);
            setTimeout(() => tab.browser.Destroy(), 200);
        }
        this.tabs = [];
    }
}
