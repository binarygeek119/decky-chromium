import { PanelSection, PanelSectionRow, ButtonItem, TextField, staticClasses, SliderField, ToggleField } from "@decky/ui";
import { definePlugin, callable, routerHook } from "@decky/api";
import { useState, useEffect } from "react";
import { FaChrome } from "react-icons/fa";
import { patchMenu } from "./patches/menuPatch";

const launchBrowser = callable<[url: string, fullscreen: boolean], any>("launch_browser");
const stopBrowser = callable<[], any>("stop_browser");
const browserStatus = callable<[], any>("browser_status");
const getHomeUrl = callable<[], any>("get_home_url");
const setHomeUrl = callable<[url: string], any>("set_home_url");
const widevineStatus = callable<[], any>("widevine_status");
const installWidevine = callable<[], any>("install_widevine");
const uninstallWidevine = callable<[], any>("uninstall_widevine");
const getSettings = callable<[], any>("get_settings");
const setMenuSettings = callable<[menu_position: number, show_menu_entry: boolean], any>("set_menu_settings");
const checkDependencies = callable<[], any>("check_dependencies");
const installDependencies = callable<[], any>("install_dependencies");
const checkUpdate = callable<[], any>("check_update");
const doUpdate = callable<[], any>("do_update");

const ChromePanel = ({menuPosition, showMenuEntry, onMenuSettingsChange}: {menuPosition:number; showMenuEntry:boolean; onMenuSettingsChange:(p:number,s:boolean)=>void}) => {
  const [url, setUrl] = useState("https://www.google.com");
  const [running, setRunning] = useState(false);
  const [widevineInstalled, setWidevineInstalled] = useState(false);
  const [widevinePath, setWidevinePath] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [menuPos, setMenuPos] = useState(menuPosition);
  const [menuEnabled, setMenuEnabled] = useState(showMenuEntry);
  const [deps, setDeps] = useState<any>(null);
  const [updateInfo, setUpdateInfo] = useState<any>(null);

  const refresh = async () => {
    try {
      const s: any = await browserStatus();
      const p = s?.result ?? s;
      if (typeof p?.running === "boolean") setRunning(p.running);
      if (p?.widevine_installed !== undefined) setWidevineInstalled(!!p.widevine_installed);
    } catch (e) {
      console.error(e);
    }
    try {
      const w: any = await widevineStatus();
      const wp = w?.result ?? w;
      if (wp?.installed !== undefined) setWidevineInstalled(!!wp.installed);
      if (wp?.path) setWidevinePath(wp.path);
    } catch (e) {
      console.error(e);
    }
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
      await refresh();
    })();
    const t = setInterval(refresh, 3000);
    return () => clearInterval(t);
  }, []);

  const onLaunch = async () => {
    setBusy(true);
    setMessage("");
    try {
      const r: any = await launchBrowser(url, true);
      const p = r?.result ?? r;
      if (p?.success) setMessage(p.already_running ? "Browser already running" : "Browser launched");
      else setMessage(`Launch failed: ${p?.error || "unknown error"}`);
      await refresh();
    } catch (e: any) {
      setMessage(`Launch failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onStop = async () => {
    setBusy(true);
    try {
      await stopBrowser();
      setMessage("Browser stopped");
      await refresh();
    } catch (e: any) {
      setMessage(`Stop failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onCheckDeps = async () => {
    setBusy(true);
    setMessage("Checking dependencies...");
    try {
      const r:any = await checkDependencies();
      const p = r?.result ?? r;
      setDeps(p);
      if (p?.ok) setMessage("Dependencies OK (PySide6 + QtWebEngine found).");
      else setMessage(`Missing dependencies. PySide6=${p?.pyside6 ?? "missing"}, QtWebEngine=${p?.qtwebengine ? "ok" : "missing"}`);
    } catch (e:any) {
      setMessage(`Dependency check failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onInstallDeps = async () => {
    setBusy(true);
    setMessage("Installing dependencies (SteamOS/pacman)... this may take a while.");
    try {
      const r:any = await installDependencies();
      const p = r?.result ?? r;
      if (p?.status) setDeps(p.status);
      if (p?.success) setMessage("Dependencies installed.");
      else setMessage(`Dependency install failed: ${p?.error || "see logs"}`);
    } catch (e:any) {
      setMessage(`Dependency install failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onCheckUpdate = async () => {
    setBusy(true);
    setMessage("Checking for updates...");
    try {
      const r:any = await checkUpdate();
      const p = r?.result ?? r;
      setUpdateInfo(p);
      if (!p?.success) setMessage(`Update check failed: ${p?.error || "unknown error"}`);
      else if (p?.update_available) setMessage(`Update available: ${p.current} → ${p.latest}`);
      else setMessage(`Up to date (v${p?.current || "?"})`);
    } catch (e:any) {
      setMessage(`Update check failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onDoUpdate = async () => {
    setBusy(true);
    setMessage("Updating plugin...");
    try {
      const r:any = await doUpdate();
      const p = r?.result ?? r;
      if (p?.success && p?.updated) setMessage(`Updated to v${p?.version || "latest"}. Restarting plugin loader...`);
      else if (p?.success && !p?.updated) setMessage(p?.message || "Already up to date.");
      else setMessage(`Update failed: ${p?.error || "unknown error"}`);
      await onCheckUpdate();
    } catch (e:any) {
      setMessage(`Update failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onInstallWidevine = async () => {
    setBusy(true);
    setMessage("Installing Widevine...");
    try {
      const r: any = await installWidevine();
      const p = r?.result ?? r;
      if (p?.success) setMessage("Widevine installed. Restart the browser to use it.");
      else setMessage(`Widevine install failed: ${p?.error || "unknown error"}`);
      await refresh();
    } catch (e: any) {
      setMessage(`Widevine install failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onUninstallWidevine = async () => {
    setBusy(true);
    try {
      const r: any = await uninstallWidevine();
      const p = r?.result ?? r;
      if (p?.success) setMessage("Widevine removed.");
      else setMessage(`Remove failed: ${p?.error || "unknown error"}`);
      await refresh();
    } catch (e: any) {
      setMessage(`Remove failed: ${String(e)}`);
    }
    setBusy(false);
  };

  const onSaveHome = async () => {
    try {
      await setHomeUrl(url);
      setMessage("Home URL saved");
    } catch (e: any) {
      setMessage(`Save failed: ${String(e)}`);
    }
  };

  return (
    <PanelSection title="Decky Chromium">
      <PanelSectionRow>
        <TextField
          label="URL / Home"
          value={url}
          onChange={(e: any) => setUrl(e?.target?.value ?? e)}
        />
      </PanelSectionRow>

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onLaunch} disabled={busy}>
          {running ? "Launch (Already Running)" : "Launch Browser (Fullscreen)"}
        </ButtonItem>
      </PanelSectionRow>

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onStop} disabled={busy || !running}>
          Stop Browser
        </ButtonItem>
      </PanelSectionRow>

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onSaveHome} disabled={busy}>
          Save Home URL
        </ButtonItem>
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

      <PanelSectionRow>
        <div style={{ fontSize: "12px", lineHeight: "1.4" }}>
          <div>Status: <b>{running ? "Running" : "Stopped"}</b></div>
          <div>Widevine: <b>{widevineInstalled ? "Installed" : "Not installed"}</b></div>
          {widevinePath ? <div style={{ opacity: 0.7, wordBreak: "break-all" }}>Path: {widevinePath}</div> : null}
          {message ? <div style={{ marginTop: "8px", color: "#ddd" }}>{message}</div> : null}
        </div>
      </PanelSectionRow>

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onInstallWidevine} disabled={busy}>
          {widevineInstalled ? "Reinstall Widevine" : "Install Widevine"}
        </ButtonItem>
      </PanelSectionRow>

      {widevineInstalled && (
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={onUninstallWidevine} disabled={busy}>
            Remove Widevine
          </ButtonItem>
        </PanelSectionRow>
      )}

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onCheckDeps} disabled={busy}>
          Check Dependencies
        </ButtonItem>
      </PanelSectionRow>

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onInstallDeps} disabled={busy}>
          Install Dependencies (SteamOS)
        </ButtonItem>
      </PanelSectionRow>

      {deps && (
        <PanelSectionRow>
          <div style={{ fontSize: "12px", lineHeight: "1.4", opacity: 0.85 }}>
            <div>Python: {String(deps.python || "")}</div>
            <div>PySide6: {String(deps.pyside6 ?? "missing")}</div>
            <div>QtWebEngine: {deps.qtwebengine ? "ok" : "missing"}</div>
          </div>
        </PanelSectionRow>
      )}

      <PanelSectionRow>
        <ButtonItem layout="below" onClick={onCheckUpdate} disabled={busy}>
          Check for Updates
        </ButtonItem>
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
          <ButtonItem layout="below" onClick={onDoUpdate} disabled={busy}>
            Update Plugin
          </ButtonItem>
        </PanelSectionRow>
      )}
    </PanelSection>
  );
};

const BrowserPage = () => {
  return (
    <div style={{ padding: "24px", color: "white" }}>
      <h1 style={{ marginBottom: "8px" }}>Decky Chromium</h1>
      <p style={{ opacity: 0.8, marginBottom: "16px" }}>Launch the fullscreen Chromium browser from the Quick Access panel settings, or use the button below.</p>
      <ButtonItem onClick={() => { launchBrowser("https://www.google.com", true).catch(console.error); }}>
        Launch Browser (Fullscreen)
      </ButtonItem>
    </div>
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
      console.error("[DeckyChrome] settings load failed", e);
    }
  };

  refreshSettings().then(() => {
    unpatch = patchMenu({
      getPosition: () => menuPosition,
      getEnabled: () => showMenuEntry,
      onClick: () => { launchBrowser("https://www.google.com", true).catch(console.error); },
    });
  });

  routerHook.addRoute("/decky-chromium", () => <BrowserPage />);

  const onMenuSettingsChange = (p:number, s:boolean) => { menuPosition = p; showMenuEntry = s; };

  return {
    name: "Decky Chromium",
    titleView: <div className={staticClasses.Title}>Decky Chromium</div>,
    content: <ChromePanel menuPosition={menuPosition} showMenuEntry={showMenuEntry} onMenuSettingsChange={onMenuSettingsChange} />,
    icon: <FaChrome />,
    onDismount() {
      try { unpatch(); } catch {}
      routerHook.removeRoute("/decky-chromium");
    },
  };
});
