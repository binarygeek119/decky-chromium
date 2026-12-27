import {
  ButtonItem,
  PanelSection,
  PanelSectionRow,
  TextField,
  Navigation
} from "@decky/ui";
import {
  callable,
  definePlugin,
  toaster,
  routerHook
} from "@decky/api";
import { useState, useEffect } from "react";
import { FaChrome } from "react-icons/fa";

// Backend callables
const isChromeInstalled = callable<[], boolean>("is_chrome_installed");
const installChrome = callable<[], boolean>("install_chrome");
const launchBrowser = callable<[url: string], boolean>("launch_browser");
const getCurrentUrl = callable<[], string>("get_current_url");
const navigateTo = callable<[url: string], boolean>("navigate_to");
const goBack = callable<[], boolean>("go_back");
const goForward = callable<[], boolean>("go_forward");
const reload = callable<[], boolean>("reload");
const closeBrowser = callable<[], boolean>("close_browser");
const getTabOrder = callable<[], number>("get_tab_order");
const setTabOrder = callable<[order: number], boolean>("set_tab_order");
const checkForUpdates = callable<[], any>("check_for_updates");
const installUpdate = callable<[url: string], any>("install_update");

function BrowserPanel() {
  const [url, setUrl] = useState("https://www.google.com");
  const [currentUrl, setCurrentUrl] = useState("");
  const [chromeInstalled, setChromeInstalled] = useState<boolean | null>(null);
  const [installing, setInstalling] = useState(false);

  useEffect(() => {
    // Check if Chrome is installed
    const checkChrome = async () => {
      try {
        const installed = await isChromeInstalled();
        setChromeInstalled(installed);
      } catch (e) {
        console.error("Failed to check Chrome installation:", e);
        setChromeInstalled(false);
      }
    };
    checkChrome();
  }, []);

  useEffect(() => {
    // Load current URL from backend
    const loadCurrentUrl = async () => {
      try {
        const url = await getCurrentUrl();
        setCurrentUrl(url);
      } catch (e) {
        console.error("Failed to get current URL:", e);
      }
    };
    loadCurrentUrl();
  }, []);

  const handleInstall = async () => {
    setInstalling(true);
    try {
      const success = await installChrome();
      if (success) {
        setChromeInstalled(true);
        toaster.toast({ title: "Chrome Installed", body: "Google Chrome has been installed successfully" });
      } else {
        toaster.toast({ title: "Install Failed", body: "Failed to install Google Chrome. Try installing manually via Discover." });
      }
    } catch (e) {
      console.error("Installation failed:", e);
      toaster.toast({ title: "Install Failed", body: "Installation failed" });
    }
    setInstalling(false);
  };

  if (chromeInstalled === null) {
    return (
      <PanelSection title="Decky Chrome">
        <PanelSectionRow>
          <div>Checking Chrome installation...</div>
        </PanelSectionRow>
      </PanelSection>
    );
  }

  if (!chromeInstalled) {
    return (
      <PanelSection title="Decky Chrome">
        <PanelSectionRow>
          <div>Google Chrome is not installed on your Steam Deck.</div>
        </PanelSectionRow>
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={handleInstall} disabled={installing}>
            {installing ? "Installing..." : "Install Google Chrome"}
          </ButtonItem>
        </PanelSectionRow>
        {installing && (
          <PanelSectionRow>
            <div style={{ fontSize: "12px", color: "#999" }}>
              This may take a few minutes...
            </div>
          </PanelSectionRow>
        )}
      </PanelSection>
    );
  }

  const handleOpenTab = () => {
    Navigation.Navigate("/decky-chrome/tab");
    Navigation.CloseSideMenus();
  };

  const handleNavigate = async () => {
    try {
      const success = await navigateTo(url);
      if (success) {
        setCurrentUrl(url);
        toaster.toast({ title: "Navigation", body: `Navigated to ${url}` });
      } else {
        toaster.toast({ title: "Error", body: "Failed to navigate" });
      }
    } catch (e) {
      console.error("Navigation failed:", e);
      toaster.toast({ title: "Error", body: "Navigation failed" });
    }
  };

  const handleLaunch = async () => {
    try {
      const success = await launchBrowser(url);
      if (success) {
        setCurrentUrl(url);
        toaster.toast({ title: "Browser", body: "Browser launched" });
      } else {
        toaster.toast({ title: "Error", body: "Failed to launch browser" });
      }
    } catch (e) {
      console.error("Launch failed:", e);
      toaster.toast({ title: "Error", body: "Failed to launch browser" });
    }
  };

  const handleBack = async () => {
    try {
      await goBack();
    } catch (e) {
      console.error("Back failed:", e);
    }
  };

  const handleForward = async () => {
    try {
      await goForward();
    } catch (e) {
      console.error("Forward failed:", e);
    }
  };

  const handleReload = async () => {
    try {
      await reload();
    } catch (e) {
      console.error("Reload failed:", e);
    }
  };

  const handleClose = async () => {
    try {
      await closeBrowser();
      toaster.toast({ title: "Browser", body: "Browser closed" });
    } catch (e) {
      console.error("Close failed:", e);
    }
  };

  return (
    <PanelSection title="Decky Chrome">
      <PanelSectionRow>
        <TextField
          label="URL"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onSubmit={handleNavigate}
        />
      </PanelSectionRow>
      <PanelSectionRow>
        <div style={{ display: "flex", gap: "8px" }}>
          <ButtonItem layout="below" onClick={handleBack}>←</ButtonItem>
          <ButtonItem layout="below" onClick={handleForward}>→</ButtonItem>
          <ButtonItem layout="below" onClick={handleReload}>⟳</ButtonItem>
        </div>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={handleLaunch}>
          Launch Browser
        </ButtonItem>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={handleOpenTab}>
          Open in Tab
        </ButtonItem>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={handleClose}>
          Close Browser
        </ButtonItem>
      </PanelSectionRow>
      {currentUrl && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#999" }}>
            Current: {currentUrl}
          </div>
        </PanelSectionRow>
      )}
    </PanelSection>
  );
}

function SettingsPanel() {
  const [chromeInstalled, setChromeInstalled] = useState<boolean | null>(null);
  const [installing, setInstalling] = useState(false);
  const [tabOrder, setTabOrder] = useState(100);
  const [tabOrderInput, setTabOrderInput] = useState("100");
  const [updateInfo, setUpdateInfo] = useState<any>(null);
  const [checkingUpdates, setCheckingUpdates] = useState(false);
  const [installingUpdate, setInstallingUpdate] = useState(false);

  useEffect(() => {
    const checkChrome = async () => {
      try {
        const installed = await isChromeInstalled();
        setChromeInstalled(installed);
      } catch (e) {
        console.error("Failed to check Chrome installation:", e);
        setChromeInstalled(false);
      }
    };
    const loadTabOrder = async () => {
      try {
        const order = await getTabOrder();
        setTabOrder(order);
        setTabOrderInput(order.toString());
      } catch (e) {
        console.error("Failed to load tab order:", e);
      }
    };
    checkChrome();
    loadTabOrder();
  }, []);

  const handleInstall = async () => {
    setInstalling(true);
    try {
      const success = await installChrome();
      if (success) {
        setChromeInstalled(true);
        toaster.toast({ title: "Chrome Installed", body: "Google Chrome has been installed successfully" });
      } else {
        toaster.toast({ title: "Install Failed", body: "Failed to install Google Chrome. Try installing manually via Discover." });
      }
    } catch (e) {
      console.error("Installation failed:", e);
      toaster.toast({ title: "Install Failed", body: "Installation failed" });
    }
    setInstalling(false);
  };

  const handleTabOrderChange = async (newValue: number) => {
    try {
      // Clamp value between 0 and 10
      const clampedValue = Math.max(0, Math.min(10, newValue));
      const success = await setTabOrder(clampedValue);
      if (success) {
        setTabOrder(clampedValue);
        setTabOrderInput(clampedValue.toString());
        toaster.toast({ title: "Tab Order Updated", body: `Chrome tab position set to ${clampedValue}` });
      } else {
        toaster.toast({ title: "Error", body: "Failed to update tab order" });
      }
    } catch (e) {
      console.error("Failed to set tab order:", e);
      toaster.toast({ title: "Error", body: "Failed to update tab order" });
    }
  };

  const handleTabOrderInputChange = (value: string) => {
    setTabOrderInput(value);
    const numValue = parseInt(value, 10);
    if (!isNaN(numValue)) {
      handleTabOrderChange(numValue);
    }
  };

  const handleCheckUpdates = async () => {
    setCheckingUpdates(true);
    try {
      const result = await checkForUpdates();
      setUpdateInfo(result);
      if (result.has_update) {
        toaster.toast({ title: "Update Available", body: `Version ${result.latest_version} is available` });
      } else if (result.error) {
        toaster.toast({ title: "Update Check Failed", body: result.error });
      } else {
        toaster.toast({ title: "Up to Date", body: `You are running the latest version (${result.current_version})` });
      }
    } catch (e) {
      console.error("Failed to check for updates:", e);
      toaster.toast({ title: "Error", body: "Failed to check for updates" });
    }
    setCheckingUpdates(false);
  };

  const handleInstallUpdate = async () => {
    if (!updateInfo || !updateInfo.download_url) {
      toaster.toast({ title: "Error", body: "No update available to install" });
      return;
    }
    
    setInstallingUpdate(true);
    try {
      toaster.toast({ title: "Installing Update", body: "Downloading and installing update..." });
      const result = await installUpdate(updateInfo.download_url);
      if (result.success) {
        toaster.toast({ title: "Update Installed", body: "Please restart the plugin to complete the update" });
        setUpdateInfo(null);
      } else {
        toaster.toast({ title: "Update Failed", body: result.error || "Failed to install update" });
      }
    } catch (e) {
      console.error("Failed to install update:", e);
      toaster.toast({ title: "Error", body: "Failed to install update" });
    }
    setInstallingUpdate(false);
  };

  if (chromeInstalled === null) {
    return (
      <PanelSection title="Settings">
        <PanelSectionRow>
          <div>Checking Chrome installation...</div>
        </PanelSectionRow>
      </PanelSection>
    );
  }

  return (
    <PanelSection title="Settings">
      <PanelSectionRow>
        <div style={{ fontSize: "14px", marginBottom: "8px" }}>
          <strong>Google Chrome Status:</strong>
        </div>
        <div style={{ color: chromeInstalled ? "#4CAF50" : "#FF9800", fontSize: "12px" }}>
          {chromeInstalled ? "✓ Installed" : "✗ Not Installed"}
        </div>
      </PanelSectionRow>
      {!chromeInstalled && (
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={handleInstall} disabled={installing}>
            {installing ? "Installing..." : "Install Google Chrome"}
          </ButtonItem>
        </PanelSectionRow>
      )}
      {installing && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#999" }}>
            This may take a few minutes...
          </div>
        </PanelSectionRow>
      )}
      {chromeInstalled && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#999" }}>
            Chrome is ready to use. You can close this settings panel.
          </div>
        </PanelSectionRow>
      )}
      <PanelSectionRow>
        <div style={{ fontSize: "14px", marginBottom: "8px" }}>
          <strong>Chrome Tab Position</strong>
        </div>
        <div style={{ fontSize: "12px", color: "#999", marginBottom: "8px" }}>
          Set where the Chrome tab appears in the menu list (0 = first, 10 = last)
        </div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
          <ButtonItem
            layout="below"
            onClick={() => handleTabOrderChange(tabOrder - 1)}
            disabled={tabOrder <= 0}
          >
            −
          </ButtonItem>
          <TextField
            value={tabOrderInput}
            onChange={(e) => handleTabOrderInputChange(e.target.value)}
            style={{ flex: 1, textAlign: "center" }}
          />
          <ButtonItem
            layout="below"
            onClick={() => handleTabOrderChange(tabOrder + 1)}
            disabled={tabOrder >= 10}
          >
            +
          </ButtonItem>
        </div>
      </PanelSectionRow>
      <PanelSectionRow>
        <div style={{ fontSize: "14px", marginBottom: "8px", marginTop: "16px" }}>
          <strong>Plugin Updates</strong>
        </div>
        <ButtonItem layout="below" onClick={handleCheckUpdates} disabled={checkingUpdates || installingUpdate}>
          {checkingUpdates ? "Checking..." : "Check for Updates"}
        </ButtonItem>
      </PanelSectionRow>
      {updateInfo && updateInfo.has_update && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#4CAF50", marginBottom: "8px" }}>
            ✓ Update Available: Version {updateInfo.latest_version}
          </div>
          <div style={{ fontSize: "12px", marginBottom: "8px" }}>
            Current: {updateInfo.current_version} → Latest: {updateInfo.latest_version}
          </div>
          {updateInfo.release_notes && (
            <div style={{ fontSize: "12px", color: "#999", marginBottom: "8px", whiteSpace: "pre-wrap" }}>
              {updateInfo.release_notes}
            </div>
          )}
          <ButtonItem layout="below" onClick={handleInstallUpdate} disabled={installingUpdate}>
            {installingUpdate ? "Installing..." : "Install Update"}
          </ButtonItem>
        </PanelSectionRow>
      )}
      {updateInfo && !updateInfo.has_update && !updateInfo.error && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#4CAF50" }}>
            ✓ You are up to date (Version {updateInfo.current_version})
          </div>
        </PanelSectionRow>
      )}
      {updateInfo && updateInfo.error && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", color: "#FF9800" }}>
            ⚠ {updateInfo.error}
          </div>
        </PanelSectionRow>
      )}
    </PanelSection>
  );
}

function ChromeTab() {
  return (
    <div style={{ padding: "20px" }}>
      <h1>Chrome Browser Tab</h1>
      <p>This is a dedicated Chrome tab. Use the Quick Access menu to control the browser.</p>
    </div>
  );
}

export default definePlugin(() => {
  console.log("Decky Chrome plugin initializing");

  // Register the Chrome tab route
  routerHook.addRoute("/decky-chrome/tab", ChromeTab);

  return {
    name: "Decky Chrome",
    titleView: <>"Decky Chrome"</>,
    content: <BrowserPanel />,
    settings: <SettingsPanel />,
    icon: <FaChrome />,
    onDismount() {
      console.log("Decky Chrome unloading");
      routerHook.removeRoute("/decky-chrome/tab");
    },
  };
});
