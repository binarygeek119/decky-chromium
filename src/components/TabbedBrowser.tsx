import { VFC, createContext, useEffect, useState } from "react"
import { getExternalTabs, subscribeExternalTabs } from "../lib/externalTabs"
import { Navigation, Tabs, showModal, sleep } from "decky-frontend-lib"
import { TabManager } from "../classes/TabManager"
import { routePath } from "../init"
import { status } from '../pluginState'
import { SteamSpinner } from "decky-frontend-lib"
import { settingsManager } from "../classes/SettingsManager"
import { UsageWarningModal } from "./UsageWarningModal"
import { BrowserStyling } from './styling'

interface TabbedBrowserProps {
    tabManager: TabManager
}

export const BrowserMountAnimationContext = createContext<{ done: boolean }>({ done: false })

export let rerenderBrowser = () => { }

export const TabbedBrowser: VFC<TabbedBrowserProps> = ({ tabManager }) => {
    const [update, setUpdate] = useState(false)
    const [activeTab, setActiveTab] = useState<string | null>(tabManager.tabHandlers.length > 0 ? tabManager.activeTab : null)
    const [mountAnimationFinished, setMountAnimationFinished] = useState(false)
    const [externalTabs, setExternalTabs] = useState(getExternalTabs())

    const activateTab = async (id: string) => {
        if (id === "__home__") {
            tabManager.activeTabLoadHome();
            return;
        }
        if (id === "__speeddial__") {
            const fallback = "http://localhost/speeddial.html";
            try {
                const { backendService } = await import("../classes/BackendService");
                const res: any = await backendService.serverApi!.callPluginMethod("get_speed_dial_url");
                const r = (res as any)?.result ?? res;
                tabManager.activeTabLoad(r?.url || fallback);
            } catch {
                tabManager.activeTabLoad(fallback);
            }
            return;
        }
        const ext = externalTabs.find(t => `__ext__${t.id}` === id);
        if (ext) {
            tabManager.activeTabLoad(ext.url);
            return;
        }
        tabManager.setActiveTabById(id)
        setActiveTab(id)
    }
    const onTitleChange = () => {
        setUpdate(state => !state)
    }

    const onCloseTab = () => {
        setActiveTab(tabManager.activeTab)
    }

    const onNewTab = () => {
        tabManager.tabHandlers[tabManager.tabHandlers.length - 1].registerOnTitleChange(onTitleChange)
        setActiveTab(tabManager.activeTab)
    }

    if (!status.running) {
        status.running = true
        tabManager.createDefaultTabs()
    }

    useEffect(() => subscribeExternalTabs(() => setExternalTabs(getExternalTabs())), [])

    useEffect(() => {
        rerenderBrowser = () => setUpdate(state => !state)
        if (!settingsManager.settings.seenWarning) {
            showModal(<UsageWarningModal
                closeModal={() => { }}
                onOk={() => { settingsManager.setSetting('seenWarning', true) }}
                onCancel={async () => {
                    Navigation.NavigateBack()
                    while (window.location.pathname === '/routes' + routePath) {
                        await sleep(100)
                    }
                    status.running = false
                    tabManager.closeAllTabs()
                }}
            />)

        }
        (async () => {
            await tabManager.loadTabPromise
            tabManager.setActiveBrowserHeader()
            setActiveTab(tabManager.activeTab)
            tabManager.registerOnNewTab(onNewTab)
            tabManager.registerOnCloseTab(onCloseTab)
            tabManager.tabHandlers.forEach(tabHandler => tabHandler.registerOnTitleChange(onTitleChange))
            setTimeout(() => {
                setMountAnimationFinished(true)
            }, 800)

        })()

        return () => {
            if (tabManager.browserViewName === tabManager.headerStore?.GetCurrentBrowserAndBackstack().browser.name) {
                tabManager.headerStore?.SetCurrentBrowserAndBackstack(null, false)
            }
        }
    }, [])

    tabManager.tabHandlers.forEach(tabHandler => {
        const footerActions = tabHandler.tab.content?.props.focusableActionProps
        if (!status.noTabBar) {
            if (footerActions?.onCancelButton) delete footerActions.onCancelButton;
            footerActions.onCancelActionDescription = 'Back';
            
        } else {
            if (!footerActions?.onCancelButton) footerActions.onCancelButton = tabHandler.tab.footer?.onCancelButton ?? (() => Navigation.NavigateBack());
            footerActions.onCancelActionDescription = tabHandler.tab.footer?.onCancelActionDescription;
        }
    })

    return (
        <div style={{ marginTop: '40px', height: 'calc(100% - 40px)', background: 'linear-gradient(to bottom, #060709 .5%, #1d2027 40%)' }} className="tabbedBrowserContainer">
            <BrowserStyling />
            {!activeTab ? <SteamSpinner /> :
                <BrowserMountAnimationContext.Provider value={{ done: mountAnimationFinished }}>
                    <Tabs
                        activeTab={activeTab}
                        onShowTab={activateTab}
                        tabs={[
                          { id: "__home__", title: "Home", content: <div /> } as any,
                          ...tabManager.tabHandlers.map(tabHandler => tabHandler.tab),
                          { id: "__speeddial__", title: "SpeedDial", content: <div /> } as any,
                          ...externalTabs.map(t => ({ id: `__ext__${t.id}`, title: t.title, content: <div /> } as any))
                        ]}
                        autoFocusContents={true}
                    />
                </BrowserMountAnimationContext.Provider>
            }
        </div >
    )
}
