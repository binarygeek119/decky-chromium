import {
  ButtonItem,
  PanelSection,
  PanelSectionRow,
  TextField,
  Navigation,
  staticClasses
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
    checkChrome();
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
