import { definePlugin, ServerAPI, staticClasses } from "decky-frontend-lib";
import { ChromeContent } from "./components/ChromeContent";
import { settingsManager } from "./classes/SettingsManager";
import { ChromeTabManager } from "./classes/ChromeTabManager";

export default definePlugin((serverApi: ServerAPI) => {
    settingsManager.init();
    const tabManager = new ChromeTabManager();

    return {
        title: <div className={staticClasses.Title}>Decky Chrome</div>,
        content: <ChromeContent tabManager={tabManager} />,
        icon: <div>🌐</div>,
        onDismount() {
            tabManager.closeAllTabs();
        },
    };
});
