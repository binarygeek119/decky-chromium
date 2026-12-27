import { definePlugin, ServerAPI, staticClasses, Router, findModuleChild } from "decky-frontend-lib";
import { FaChrome } from "react-icons/fa";
import { useEffect, useState, VFC } from "react";
import { routePath } from "./init";
import { patchMenu } from "./menuPatch";

const BrowserContainer: VFC<any> = findModuleChild((mod: any) => {
  if (typeof mod !== "object") return undefined;
  for (let prop in mod) {
    if (typeof mod[prop] === "function") {
      const f = mod[prop].toString();
      if (f.includes("displayURLBar") && f.includes("BExternalTriggeredLoad()")) return mod[prop];
    }
  }
});

const getWindowRouter = () => (Router as any).WindowStore?.GamepadUIMainWindowInstance;

const ChromiumBrowser: VFC = () => {
  const [browser, setBrowser] = useState<any>(null);

  useEffect(() => {
    const wr = getWindowRouter();
    if (!wr?.CreateBrowserView) return;
    const b = wr.CreateBrowserView("DeckyChromium");
    b.LoadURL("https://www.google.com");
    setBrowser(b);
    try {
      const headerStore = (wr as any).HeaderStore;
      headerStore?.SetCurrentBrowserAndBackstack?.(b, true);
    } catch {}
    return () => {
      try { b.m_browserView?.SetVisible?.(false); } catch {}
      try { b.Destroy?.(); } catch {}
    };
  }, []);

  if (!browser) return <div style={{ color: "white", padding: "20px" }}>Loading browser...</div>;
  if (!BrowserContainer) return <div style={{ color: "white", padding: "20px" }}>BrowserContainer not found.</div>;

  return (
    <div style={{ marginTop: "40px", height: "calc(100% - 40px)", background: "#0e141b" }}>
      <BrowserContainer
        browser={browser}
        className={"browserContainer"}
        visible={true}
        hideForModals={true}
        external={true}
        displayURLBar={true}
        autoFocus={true}
      />
    </div>
  );
};



export default definePlugin((serverApi: ServerAPI) => {
  try {
    (serverApi as any).routerHook.addRoute(routePath, () => <ChromiumBrowser />, { exact: true });
  } catch (e) {
    console.error("[DeckyChromium] route add failed", e);
  }
  let unpatch = () => {};
  try { unpatch = patchMenu(); } catch (e) { console.error("[DeckyChromium] menu patch failed", e); }
  return {
    title: <div className={staticClasses.Title}>Decky Chromium</div>,
    content: <div style={{ padding: "8px" }}>Open Chromium from the side menu.</div>,
    icon: <FaChrome />,
    onDismount() {
      try { (serverApi as any).routerHook.removeRoute(routePath); } catch {}
      try { unpatch(); } catch {}
    },
  };
});
