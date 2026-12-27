import { PanelSection, PanelSectionRow, ButtonItem, TextField, staticClasses, SliderField, ToggleField } from "@decky/ui";
import { definePlugin, callable, routerHook } from "@decky/api";
import { useState, useEffect, useRef } from "react";
import { FaChrome } from "react-icons/fa";
import { patchMenu } from "./patches/menuPatch";

const getHomeUrl = callable<[], any>("get_home_url");
const setHomeUrl = callable<[url: string], any>("set_home_url");
const widevineStatus = callable<[], any>("widevine_status");
const installWidevine = callable<[], any>("install_widevine");
const uninstallWidevine = callable<[], any>("uninstall_widevine");
const getSettings = callable<[], any>("get_settings");
const setMenuSettings = callable<[menu_position: number, show_menu_entry: boolean], any>("set_menu_settings");
const checkUpdate = callable<[], any>("check_update");
const doUpdate = callable<[], any>("do_update");
const openChromiumPage = callable<[url?: string], any>("open_chromium_page");
const hideChromiumPage = callable<[], any>("hide_chromium_page");
const sendMouseMove = callable<[dx: number, dy: number], any>("send_mouse_move");
const sendMouseClick = callable<[button: string], any>("send_mouse_click");
const navigateChromium = callable<[url: string], any>("navigate_chromium");
const addSpeedDial = callable<[url: string, title: string], any>("add_speed_dial");
const getSpeedDial = callable<[], any>("get_speed_dial");

const SpeedDialPage = () => {
  const [items, setItems] = useState<any[]>([]);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => { hideChromiumPage().catch(() => {}); }, []);

  const load = async () => {
    try {
      const r:any = await getSpeedDial();
      const p = r?.result ?? r;
      setItems(Array.isArray(p?.items) ? p.items : []);
    } catch (e) { console.error(e); }
  };

  useEffect(() => { load(); }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const el = containerRef.current;
      if (!el) return;
      if (e.key === "PageUp") { e.preventDefault(); el.scrollBy({ top: -300, behavior: "smooth" }); }
      if (e.key === "PageDown") { e.preventDefault(); el.scrollBy({ top: 300, behavior: "smooth" }); }
    };
    window.addEventListener("keydown", onKeyDown);

    let raf = 0;
    const poll = () => {
      const el = containerRef.current;
      const pads = (navigator.getGamepads ? navigator.getGamepads() : []) as any[];
      for (const gp of pads) {
        if (!gp || !el) continue;
        // L1 / R1 as requested
        if (gp.buttons?.[4]?.pressed) el.scrollBy({ top: -20, behavior: "auto" });
        if (gp.buttons?.[5]?.pressed) el.scrollBy({ top: 20, behavior: "auto" });
      }
      raf = requestAnimationFrame(poll);
    };
    raf = requestAnimationFrame(poll);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      cancelAnimationFrame(raf);
    };
  }, []);

  const openItem = async (url: string) => {
    try { await navigateChromium(url); } catch (e) { console.error(e); }
    try { (routerHook as any).navigate?.("/decky-chromium/browser"); } catch {}
  };

  const faviconFor = (url: string) => {
    try {
      const u = new URL(url);
      return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(u.hostname)}&sz=128`;
    } catch {
      return "";
    }
  };

  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", background: "#0e141b", color: "white" }}>
      <div style={{ padding: "16px 24px", borderBottom: "1px solid #2a2f36" }}>
        <h2 style={{ margin: 0 }}>Speed Dial</h2>
        <div style={{ opacity: 0.7, fontSize: "12px", marginTop: "4px" }}>Saved pages</div>
      </div>

      <div ref={containerRef} style={{ flex: 1, overflowY: "auto", padding: "24px" }}>
        {items.length === 0 ? (
          <div style={{ opacity: 0.7 }}>No saved pages yet. Use the SpeedDial button in the browser URL bar.</div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))", gap: "16px" }}>
            {items.map((item: any, idx: number) => (
              <button
                key={item.url + idx}
                onClick={() => openItem(item.url)}
                style={{
                  background: "#1a1f26",
                  border: "1px solid #2f3640",
                  borderRadius: "8px",
                  padding: "16px",
                  color: "white",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  gap: "10px",
                  minHeight: "140px"
                }}
              >
                <img
                  src={faviconFor(item.url)}
                  alt=""
                  style={{ width: "64px", height: "64px", borderRadius: "8px", background: "#111" }}
                  onError={(e: any) => { e.target.style.display = "none"; }}
                />
                <div style={{ fontSize: "14px", textAlign: "center", wordBreak: "break-word" }}>
                  {item.title || item.url}
                </div>
                <div style={{ fontSize: "11px", opacity: 0.6, textAlign: "center", wordBreak: "break-word" }}>
                  {item.url}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      <div style={{ padding: "10px 24px", borderTop: "1px solid #2a2f36", fontSize: "12px", opacity: 0.8, display: "flex", justifyContent: "space-between" }}>
        <div>L1 / R1: Scroll up/down</div>
        <div>{items.length} saved</div>
      </div>
    </div>
  );
};

const BrowserPage = () => {
  const [url, setUrl] = useState("https://www.google.com");
  const [busy, setBusy] = useState(false);
  const [showMenu, setShowMenu] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        // prevent Steam keyboard popup by blurring focus
        try { (document.activeElement as any)?.blur?.(); } catch {}
        const h:any = await getHomeUrl();
        const hp = h?.result ?? h;
        if (!cancelled && hp?.home_url) setUrl(hp.home_url);
        await openChromiumPage(hp?.home_url || "https://www.google.com");
        setTimeout(() => { try { (document.activeElement as any)?.blur?.(); } catch {} }, 300);
      } catch (e) { console.error(e); }
    })();

    const checkRoute = () => {
      const p = window.location?.pathname || "";
      if (p !== "/decky-chromium/browser") {
        hideChromiumPage().catch(() => {});
      } else {
        openChromiumPage().catch(() => {});
      }
    };
    window.addEventListener("popstate", checkRoute);
    const t = setInterval(checkRoute, 500);

    let raf = 0;
    let lastL2 = false;
    let lastR2 = false;
    let lastStart = false;
    const poll = () => {
      const pads = (navigator.getGamepads ? navigator.getGamepads() : []) as any[];
      for (const gp of pads) {
        if (!gp) continue;
        const axX = gp.axes?.[2] ?? 0;
        const axY = gp.axes?.[3] ?? 0;
        const dead = 0.2;
        const dx = Math.abs(axX) > dead ? axX * 18 : 0;
        const dy = Math.abs(axY) > dead ? axY * 18 : 0;
        if (dx !== 0 || dy !== 0) sendMouseMove(dx, dy).catch(() => {});

        const l2 = !!gp.buttons?.[6]?.pressed;
        const r2 = !!gp.buttons?.[7]?.pressed;
        const start = !!gp.buttons?.[9]?.pressed;
        if (l2 && !lastL2) sendMouseClick("left").catch(() => {});
        if (r2 && !lastR2) sendMouseClick("right").catch(() => {});
        if (start && !lastStart) setShowMenu((m) => !m);
        lastL2 = l2; lastR2 = r2; lastStart = start;
      }
      raf = requestAnimationFrame(poll);
    };
    raf = requestAnimationFrame(poll);

    return () => {
      cancelled = true;
      window.removeEventListener("popstate", checkRoute);
      clearInterval(t);
      cancelAnimationFrame(raf);
      hideChromiumPage().catch(console.error);
    };
  }, []);

  const go = async () => {
    const u = (url || "").trim();
    if (!u) return;
    setBusy(true);
    try { await navigateChromium(u); } catch(e) { console.error(e); }
    setBusy(false);
  };

  const addToSpeedDial = async () => {
    const u = (url || "").trim();
    if (!u) return;
    setBusy(true);
    try { await addSpeedDial(u, u); } catch(e) { console.error(e); }
    setBusy(false);
  };

  const closeBrowser = async () => {
    setShowMenu(false);
    try { await closeChromium(); } catch (e) { console.error(e); }
  };

  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", position: "relative" }}>
      <div style={{ display: "flex", gap: "8px", padding: "8px", background: "#0e141b", alignItems: "center" }}>
        <input
          value={url}
          onChange={(e: any) => setUrl(e?.target?.value ?? "")}
          onKeyDown={(e: any) => { if (e.key === "Enter") go(); }}
          placeholder="Enter URL..."
          autoFocus={false}
          tabIndex={-1}
          style={{ flex: 1, padding: "8px", borderRadius: "4px", border: "1px solid #333", background: "#1a1f26", color: "white" }}
        />
        <ButtonItem onClick={go} disabled={busy}>Go</ButtonItem>
        <ButtonItem onClick={addToSpeedDial} disabled={busy}>SpeedDial</ButtonItem>
        <ButtonItem onClick={() => { (routerHook as any).navigate?.("/decky-chromium"); }} disabled={busy}>SpeedDial</ButtonItem>
      </div>
      <div style={{ flex: 1 }} />

      {showMenu && (
        <div style={{ position: "absolute", top: "60px", right: "20px", background: "#1a1f26", border: "1px solid #444", borderRadius: "8px", padding: "12px", zIndex: 9999, minWidth: "220px" }}>
          <div style={{ marginBottom: "8px", fontWeight: "bold" }}>Browser Menu</div>
          <ButtonItem onClick={closeBrowser}>Close Browser</ButtonItem>
          <ButtonItem onClick={() => setShowMenu(false)}>Cancel</ButtonItem>
        </div>
      )}
    </div>
  );
};

const ChromePanel = ({menuPosition, showMenuEntry, onMenuSettingsChange}: {menuPosition:number; showMenuEntry:boolean; onMenuSettingsChange:(p:number,s:boolean)=>void}) => {
  const [url, setUrl] = useState("https://www.google.com");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [menuPos, setMenuPos] = useState(menuPosition);
  const [menuEnabled, setMenuEnabled] = useState(showMenuEntry);
  const [updateInfo, setUpdateInfo] = useState<any>(null);
  const [widevineInstalled, setWidevineInstalled] = useState(false);
  const [widevinePath, setWidevinePath] = useState("");

  const refreshWidevine = async () => {
    try {
      const r:any = await widevineStatus();
      const p = r?.result ?? r;
      if (p?.installed !== undefined) setWidevineInstalled(!!p.installed);
      if (p?.path) setWidevinePath(p.path);
    } catch {}
  };

  useEffect(() => {
    (async () => {
      try {
        const h: any = await getHomeUrl();
        const hp = h?.result ?? h;
        if (hp?.home_url) setUrl(hp.home_url);
      } catch {}
      try {
        const gs:any = await getSettings();
        const gp = gs?.result ?? gs;
        if (typeof gp?.menu_position === "number") setMenuPos(gp.menu_position);
        if (typeof gp?.show_menu_entry === "boolean") setMenuEnabled(gp.show_menu_entry);
      } catch {}
      await refreshWidevine();
    })();
  }, []);

  const onSaveHome = async () => {
    try { await setHomeUrl(url); setMessage("Home URL saved"); } catch (e:any) { setMessage(`Save failed: ${String(e)}`); }
  };

  const onOpen = async () => {
    setBusy(true); setMessage("");
    try {
      const r:any = await openChromiumPage(url);
      const p = r?.result ?? r;
      if (p?.success) setMessage("Opened Chromium page in Steam UI.");
      else setMessage(`Open failed: ${p?.error || "unknown error"}`);
    } catch (e:any) { setMessage(`Open failed: ${String(e)}`); }
    setBusy(false);
  };

  const onCheckUpdate = async () => {
    setBusy(true); setMessage("Checking for updates...");
    try {
      const r:any = await checkUpdate();
      const p = r?.result ?? r;
      setUpdateInfo(p);
      if (!p?.success) setMessage(`Update check failed: ${p?.error || "unknown error"}`);
      else if (p?.update_available) setMessage(`Update available: ${p.current} → ${p.latest}`);
      else setMessage(`Up to date (v${p?.current || "?"})`);
    } catch (e:any) { setMessage(`Update check failed: ${String(e)}`); }
    setBusy(false);
  };

  const onInstallWidevine = async () => {
    setBusy(true); setMessage("Installing Widevine for Steam CEF...");
    try {
      const r:any = await installWidevine();
      const p = r?.result ?? r;
      if (p?.success) setMessage("Widevine installed. Restart Steam for it to take effect.");
      else setMessage(`Widevine install failed: ${p?.error || "unknown error"}`);
      await refreshWidevine();
    } catch (e:any) { setMessage(`Widevine install failed: ${String(e)}`); }
    setBusy(false);
  };

  const onUninstallWidevine = async () => {
    setBusy(true);
    try {
      const r:any = await uninstallWidevine();
      const p = r?.result ?? r;
      if (p?.success) setMessage("Widevine removed. Restart Steam for changes to take effect.");
      else setMessage(`Remove failed: ${p?.error || "unknown error"}`);
      await refreshWidevine();
    } catch (e:any) { setMessage(`Remove failed: ${String(e)}`); }
    setBusy(false);
  };

  const onDoUpdate = async () => {
    setBusy(true); setMessage("Updating plugin...");
    try {
      const r:any = await doUpdate();
      const p = r?.result ?? r;
      if (p?.success && p?.updated) setMessage(`Updated to v${p?.version || "latest"}. Restarting plugin loader...`);
      else if (p?.success && !p?.updated) setMessage(p?.message || "Already up to date.");
      else setMessage(`Update failed: ${p?.error || "unknown error"}`);
      await onCheckUpdate();
    } catch (e:any) { setMessage(`Update failed: ${String(e)}`); }
    setBusy(false);
  };

  return (
    <PanelSection title="Decky Chromium">
      <PanelSectionRow>
        <TextField label="Home URL" value={url} onChange={(e: any) => setUrl(e?.target?.value ?? e)} />
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onOpen} disabled={busy}>Open Browser Page</ButtonItem>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onSaveHome} disabled={busy}>Save Home URL</ButtonItem>
      </PanelSectionRow>
      <PanelSectionRow>
        <ToggleField
          label="Show Browser in side menu"
          checked={menuEnabled}
          onChange={async (v:boolean) => {
            setMenuEnabled(v);
            onMenuSettingsChange(menuPos, v);
            try { await setMenuSettings(menuPos, v); setMessage("Menu setting saved (restart Steam to fully apply)"); } catch(e:any){ setMessage(String(e)); }
          }}
        />
      </PanelSectionRow>
      <PanelSectionRow>
        <SliderField
          label="Side menu position"
          value={menuPos}
          min={1}
          max={9}
          step={1}
          showValue={true}
          onChange={async (v:number) => {
            const n = Math.round(v);
            setMenuPos(n);
            onMenuSettingsChange(n, menuEnabled);
            try { await setMenuSettings(n, menuEnabled); } catch(e:any){ console.error(e); }
          }}
        />
      </PanelSectionRow>

      {message ? (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", lineHeight: "1.4" }}>{message}</div>
        </PanelSectionRow>
      ) : null}

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onCheckUpdate} disabled={busy}>Check for Updates</ButtonItem>
      </PanelSectionRow>
      {updateInfo?.success && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", lineHeight: "1.4" }}>
            <div>Current: <b>v{String(updateInfo.current || "?")}</b></div>
            <div>Latest: <b>v{String(updateInfo.latest || "?")}</b></div>
            {updateInfo.update_available ? <div style={{ color: "#7CFC98" }}>Update available</div> : <div style={{ opacity: 0.8 }}>Up to date</div>}
          </div>
        </PanelSectionRow>
      )}
      {updateInfo?.success && updateInfo?.update_available && (
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={onDoUpdate} disabled={busy}>Update Plugin</ButtonItem>
        </PanelSectionRow>
      )}

      <PanelSectionRow>
        <div style={{ fontSize: "12px", lineHeight: "1.4" }}>
          <div>Widevine (Steam CEF): <b>{widevineInstalled ? "Installed" : "Not installed"}</b></div>
          {widevinePath ? <div style={{ opacity: 0.7, wordBreak: "break-all" }}>{widevinePath}</div> : null}
        </div>
      </PanelSectionRow>
      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onInstallWidevine} disabled={busy}>
          {widevineInstalled ? "Reinstall Widevine" : "Install Widevine"}
        </ButtonItem>
      </PanelSectionRow>
      {widevineInstalled && (
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={onUninstallWidevine} disabled={busy}>Remove Widevine</ButtonItem>
        </PanelSectionRow>
      )}
    </PanelSection>
  );
};

export default definePlugin(() => {
  let menuPosition = 5;
  let showMenuEntry = true;
  let unpatch = () => {};

  const refreshSettings = async () => {
    try {
      const r:any = await getSettings();
      const p = r?.result ?? r;
      if (typeof p?.menu_position === "number") menuPosition = p.menu_position;
      if (typeof p?.show_menu_entry === "boolean") showMenuEntry = p.show_menu_entry;
    } catch (e) {
      console.error("[DeckyChromium] settings load failed", e);
    }
  };

  refreshSettings().then(() => {
    unpatch = patchMenu({
      getPosition: () => menuPosition,
      getEnabled: () => showMenuEntry,
      onClick: () => { openChromiumPage().catch(console.error); },
    });
  });

  routerHook.addRoute("/decky-chromium", () => <SpeedDialPage />);
  routerHook.addRoute("/decky-chromium/browser", () => <BrowserPage />);

  const onMenuSettingsChange = (p:number, s:boolean) => { menuPosition = p; showMenuEntry = s; };

  return {
    name: "Decky Chromium",
    titleView: <div className={staticClasses.Title}>Decky Chromium</div>,
    content: <ChromePanel menuPosition={menuPosition} showMenuEntry={showMenuEntry} onMenuSettingsChange={onMenuSettingsChange} />,
    icon: <FaChrome />,
    onDismount() {
      try { unpatch(); } catch {}
      routerHook.removeRoute("/decky-chromium");
      routerHook.removeRoute("/decky-chromium/browser");
    },
  };
});
