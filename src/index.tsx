import {
  ButtonItem,
  PanelSection,
  PanelSectionRow,
  TextField,
  staticClasses
} from "@decky/ui";
import {
  callable,
  definePlugin,
  toaster
} from "@decky/api";
import { useState, useEffect } from "react";
import { FaChrome } from "react-icons/fa";

// Backend callables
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
    <PanelSection title="Decky Chromium">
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

export default definePlugin(() => {
  console.log("Decky Chrome plugin initializing");

  return {
    name: "Decky Chrome",
    titleView: <>"Decky Chrome"</>,
    content: <BrowserPanel />,
    icon: <FaChrome />,
    onDismount() {
      console.log("Decky Chrome unloading");
    },
  };
});
