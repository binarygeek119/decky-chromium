import { PanelSection, PanelSectionRow, ButtonItem, TextField, staticClasses, SliderField, ToggleField } from "@decky/ui";
import { definePlugin, callable } from "@decky/api";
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

const ChromePanel = ({menuPosition, showMenuEntry, onMenuSettingsChange}: {menuPosition:number; showMenuEntry:boolean; onMenuSettingsChange:(p:number,s:boolean)=>void}) => {
  const [url, setUrl] = useState("https://www.google.com");
  const [running, setRunning] = useState(false);
  const [widevineInstalled, setWidevineInstalled] = useState(false);
  const [widevinePath, setWidevinePath] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [menuPos, setMenuPos] = useState(menuPosition);
  const [menuEnabled, setMenuEnabled] = useState(showMenuEntry);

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
    <PanelSection title="Decky Chrome (Chromium)">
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

  const onMenuSettingsChange = (p:number, s:boolean) => { menuPosition = p; showMenuEntry = s; };

  return {
    name: "Decky Chrome",
    titleView: <div className={staticClasses.Title}>Decky Chrome</div>,
    content: <ChromePanel menuPosition={menuPosition} showMenuEntry={showMenuEntry} onMenuSettingsChange={onMenuSettingsChange} />,
    icon: <FaChrome />,
    onDismount() {
      try { unpatch(); } catch {}
    },
  };
});
