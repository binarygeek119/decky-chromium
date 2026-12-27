import json
import os
import subprocess
import shutil
import urllib.request
import zipfile
import tarfile
import sys
from pathlib import Path

# Ensure plugin dir is importable (Decky loader context)
PLUGIN_DIR_PATH = os.path.dirname(__file__)
if PLUGIN_DIR_PATH not in sys.path:
    sys.path.insert(0, PLUGIN_DIR_PATH)
PY_MODULES = os.path.join(PLUGIN_DIR_PATH, "py_modules")
if os.path.isdir(PY_MODULES) and PY_MODULES not in sys.path:
    sys.path.insert(0, PY_MODULES)

import decky
from settings import SettingsManager
from tab_utils.tab import create_chromium_tab, setup_chromium_tab, boot_chromium
from tab_utils.cdp import get_tab
from asyncio import sleep

PLUGIN_DIR = Path(decky.DECKY_PLUGIN_DIR)


class Plugin:
    def __init__(self):
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
        self.chromium_tab = None
        self.shared_js_tab = None

    async def _main(self):
        decky.logger.info("Decky Chromium plugin loaded")
        try:
            await self._init_chromium_tab()
        except Exception as e:
            decky.logger.error(f"Failed to init Steam CEF browser tab: {e}")

    async def _unload(self):
        decky.logger.info("Decky Chromium unloading")
        try:
            if self.shared_js_tab:
                await self.shared_js_tab.open_websocket()
                await self.shared_js_tab.evaluate("""
                    if (window.CHROMIUM_TAB) {
                        try { window.CHROMIUM_TAB.m_browserView.SetVisible(false); } catch(e) {}
                        try { window.CHROMIUM_TAB.Destroy(); } catch(e) {}
                        window.CHROMIUM_TAB = undefined;
                    }
                """)
                await self.shared_js_tab.close_websocket()
        except Exception:
            pass

    async def _init_chromium_tab(self):
        home = self.settings.getSetting("home_url", "https://www.google.com")
        self.chromium_tab = await create_chromium_tab(home)
        await setup_chromium_tab(self.chromium_tab)
        await boot_chromium(self.chromium_tab, home)
        self.shared_js_tab = await get_tab("SharedJSContext")
        await self.shared_js_tab.open_websocket()
        decky.logger.info("Steam CEF Chromium tab initialized")

    async def open_chromium_page(self, url: str = None) -> dict:
        try:
            if not self.chromium_tab:
                await self._init_chromium_tab()
            if not self.shared_js_tab:
                self.shared_js_tab = await get_tab("SharedJSContext")
                await self.shared_js_tab.open_websocket()
            if url:
                await self.shared_js_tab.evaluate(f"window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.LoadURL({json.dumps(url)});")
            await self.shared_js_tab.evaluate("""
                if (window.CHROMIUM_TAB) {
                    const w = (window.screen?.width || window.outerWidth || 1280);
                    const h = (window.screen?.height || window.outerHeight || 800);
                    const ww = (w > 10 ? w : 1280);
                    const hh = (h > 10 ? h : 800);
                    window.CHROMIUM_TAB.WIDTH = ww;
                    window.CHROMIUM_TAB.HEIGHT = hh;
                    window.CHROMIUM_TAB.m_browserView.SetBounds(0, 0, ww, hh);
                    window.CHROMIUM_TAB.m_browserView.SetVisible(true);
                    window.CHROMIUM_TAB.m_browserView.SetFocus(true);
                }
            """)
            return {"success": True}
        except Exception as e:
            decky.logger.exception(f"open_chromium_page failed: {e}")
            return {"success": False, "error": str(e)}

    async def hide_chromium_page(self) -> dict:
        try:
            if self.shared_js_tab:
                await self.shared_js_tab.evaluate("window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.SetVisible(false); window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.SetFocus(false);")
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def close_chromium(self) -> dict:
        """Hide and destroy the embedded browser view."""
        try:
            if self.shared_js_tab:
                await self.shared_js_tab.open_websocket()
                await self.shared_js_tab.evaluate("""
                    if (window.CHROMIUM_TAB) {
                        try { window.CHROMIUM_TAB.m_browserView.SetVisible(false); } catch(e) {}
                        try { window.CHROMIUM_TAB.Destroy(); } catch(e) {}
                        window.CHROMIUM_TAB = undefined;
                    }
                """)
            self.chromium_tab = None
            return {"success": True}
        except Exception as e:
            decky.logger.exception(f"close_chromium failed: {e}")
            return {"success": False, "error": str(e)}

    async def navigate_chromium(self, url: str) -> dict:
        try:
            if not url:
                return {"success": False, "error": "URL required"}
            if not self.chromium_tab:
                await self._init_chromium_tab()
            if not self.shared_js_tab:
                self.shared_js_tab = await get_tab("SharedJSContext")
                await self.shared_js_tab.open_websocket()
            await self.shared_js_tab.evaluate(f"window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.LoadURL({json.dumps(url)});")
            return {"success": True, "url": url}
        except Exception as e:
            decky.logger.exception(f"navigate_chromium failed: {e}")
            return {"success": False, "error": str(e)}

    async def get_current_url(self) -> dict:
        # Best-effort: not tracked; return home as fallback
        return {"success": True, "url": self.settings.getSetting("home_url", "https://www.google.com")}

    async def send_mouse_move(self, dx: float, dy: float) -> dict:
        try:
            if not self.chromium_tab:
                return {"success": False, "error": "No tab"}
            # Store cursor in memory
            cur = getattr(self, "_cursor", {"x": 640, "y": 400})
            cur["x"] = max(0, min(1280, cur["x"] + float(dx)))
            cur["y"] = max(0, min(800, cur["y"] + float(dy)))
            self._cursor = cur
            await self.chromium_tab.open_websocket()
            await self.chromium_tab._send_devtools_cmd({
                "method": "Input.dispatchMouseEvent",
                "params": {"type": "mouseMoved", "x": cur["x"], "y": cur["y"], "pointerType": "mouse"}
            }, False)
            await self.chromium_tab.close_websocket()
            return {"success": True, "x": cur["x"], "y": cur["y"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_mouse_click(self, button: str = "left") -> dict:
        try:
            if not self.chromium_tab:
                return {"success": False, "error": "No tab"}
            cur = getattr(self, "_cursor", {"x": 640, "y": 400})
            btn = "left" if button != "right" else "right"
            await self.chromium_tab.open_websocket()
            for t in ("mousePressed", "mouseReleased"):
                await self.chromium_tab._send_devtools_cmd({
                    "method": "Input.dispatchMouseEvent",
                    "params": {
                        "type": t,
                        "x": cur["x"],
                        "y": cur["y"],
                        "button": btn,
                        "clickCount": 1,
                        "pointerType": "mouse"
                    }
                }, False)
            await self.chromium_tab.close_websocket()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # -------------------------
    # Widevine (Steam CEF)
    # -------------------------
    def _steam_widevine_dir(self) -> Path:
        return Path(os.path.expanduser("~/.local/share/Steam/config/widevine"))

    def _widevine_installed(self) -> bool:
        d = self._steam_widevine_dir()
        return any(d.rglob("libwidevinecdm*.so")) or any(d.rglob("manifest.json"))

    async def widevine_status(self) -> dict:
        d = self._steam_widevine_dir()
        return {"success": True, "installed": self._widevine_installed(), "path": str(d)}

    async def install_widevine(self) -> dict:
        """Install Widevine CDM for Steam CEF by extracting from Chrome deb."""
        try:
            target = self._steam_widevine_dir()
            target.mkdir(parents=True, exist_ok=True)

            url = "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb"
            deb_path = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "chrome.deb"
            extract_dir = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "chrome_extract"
            if extract_dir.exists():
                shutil.rmtree(extract_dir)
            extract_dir.mkdir(parents=True, exist_ok=True)

            decky.logger.info(f"Downloading Chrome package for Widevine from {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "decky-chrome"})
            import ssl
            data = None
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = resp.read()
            except Exception as e:
                decky.logger.warning(f"Widevine download SSL/default failed, retrying with fallback: {e}")
                ctx = ssl.create_default_context()
                try:
                    import certifi
                    ctx = ssl.create_default_context(cafile=certifi.where())
                except Exception:
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=180, context=ctx) as resp:
                    data = resp.read()
            deb_path.write_bytes(data)

            def extract_ar(ar_path: Path, out_dir: Path):
                b = ar_path.read_bytes()
                if not b.startswith(b"!<arch>\n"):
                    raise RuntimeError("Not an ar archive")
                pos = 8
                while pos + 60 <= len(b):
                    header = b[pos:pos+60]
                    name = header[0:16].decode("utf-8", errors="ignore").strip()
                    size = int(header[48:58].decode("utf-8", errors="ignore").strip() or "0")
                    pos += 60
                    payload = b[pos:pos+size]
                    if name.startswith("data.tar"):
                        (out_dir / name).write_bytes(payload)
                    pos += size
                    if pos % 2 == 1:
                        pos += 1

            extract_ar(deb_path, extract_dir)
            data_tar = next(extract_dir.glob("data.tar*"), None)
            if not data_tar:
                return {"success": False, "error": "data.tar not found in Chrome package"}

            mode = "r:xz" if data_tar.name.endswith(".xz") else "r:gz" if data_tar.name.endswith(".gz") else "r:*"
            with tarfile.open(data_tar, mode) as tf:
                for m in tf.getmembers():
                    if "WidevineCdm" in m.name and m.isfile():
                        tf.extract(m, extract_dir)

            copied = []
            for root, dirs, files in os.walk(extract_dir):
                for name in files:
                    if name in ("libwidevinecdm.so", "manifest.json", "LICENSE", "LICENSE.txt") or name.startswith("libwidevinecdm"):
                        src = Path(root) / name
                        dst = target / name
                        shutil.copy2(src, dst)
                        copied.append(name)

            try:
                deb_path.unlink()
            except Exception:
                pass

            if not copied:
                return {"success": False, "error": "Widevine files not found in Chrome package", "path": str(target)}

            decky.logger.info(f"Widevine installed to {target}: {copied}")
            return {"success": True, "installed": True, "path": str(target), "files": copied, "note": "Restart Steam for Widevine to take effect."}
        except Exception as e:
            decky.logger.exception(f"Widevine install failed: {e}")
            return {"success": False, "error": str(e)}

    async def uninstall_widevine(self) -> dict:
        try:
            d = self._steam_widevine_dir()
            if d.exists():
                shutil.rmtree(d)
            return {"success": True, "installed": False}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # -------------------------
    # Settings
    # -------------------------
    async def set_home_url(self, url: str) -> dict:
        self.settings.setSetting("home_url", url)
        return {"success": True, "home_url": url}

    async def get_home_url(self) -> dict:
        return {"success": True, "home_url": self.settings.getSetting("home_url", "https://www.google.com")}

    async def get_settings(self) -> dict:
        return {
            "success": True,
            "home_url": self.settings.getSetting("home_url", "https://www.google.com"),
            "menu_position": self.settings.getSetting("menu_position", 5),
            "show_menu_entry": self.settings.getSetting("show_menu_entry", True),
        }

    async def set_menu_settings(self, menu_position: int = 5, show_menu_entry: bool = True) -> dict:
        try:
            menu_position = max(1, min(9, int(menu_position)))
        except Exception:
            menu_position = 5
        self.settings.setSetting("menu_position", menu_position)
        self.settings.setSetting("show_menu_entry", bool(show_menu_entry))
        return {"success": True, "menu_position": menu_position, "show_menu_entry": bool(show_menu_entry)}

    # -------------------------
    # Speed Dial
    # -------------------------
    async def get_speed_dial(self) -> dict:
        items = self.settings.getSetting("speed_dial", [])
        if not isinstance(items, list):
            items = []
        return {"success": True, "items": items}

    async def add_speed_dial(self, url: str, title: str = "") -> dict:
        url = (url or "").strip()
        if not url:
            return {"success": False, "error": "URL is required"}
        items = self.settings.getSetting("speed_dial", [])
        if not isinstance(items, list):
            items = []
        # avoid duplicates
        if not any((i.get("url") == url) for i in items if isinstance(i, dict)):
            items.append({"url": url, "title": (title or url).strip()})
            self.settings.setSetting("speed_dial", items)
        return {"success": True, "items": items}

    async def remove_speed_dial(self, url: str) -> dict:
        url = (url or "").strip()
        items = self.settings.getSetting("speed_dial", [])
        if not isinstance(items, list):
            items = []
        items = [i for i in items if not (isinstance(i, dict) and i.get("url") == url)]
        self.settings.setSetting("speed_dial", items)
        return {"success": True, "items": items}

    def _speed_dial_path(self) -> Path:
        p = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "speeddial.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    async def get_speed_dial_url(self) -> dict:
        path = self._speed_dial_path()
        self._write_speed_dial_html(path)
        return {"success": True, "url": path.as_uri()}

    def _write_speed_dial_html(self, path: Path):
        items = self.settings.getSetting("speed_dial", [])
        if not isinstance(items, list):
            items = []
        import html, json as _json
        cards = []
        for item in items:
            if not isinstance(item, dict): continue
            url = str(item.get("url",""))
            title = str(item.get("title") or url)
            try:
                from urllib.parse import urlparse
                host = urlparse(url).hostname or url
            except Exception:
                host = url
            favicon = f"https://www.google.com/s2/favicons?domain={host}&sz=128"
            cards.append(f"""
            <a class="card" href="{html.escape(url)}">
              <img class="icon" src="{html.escape(favicon)}" alt="">
              <div class="title">{html.escape(title)}</div>
              <div class="url">{html.escape(url)}</div>
            </a>""")
        cards_html = "\n".join(cards) if cards else '<div class="empty">No saved pages yet. Use the SpeedDial button in the URL bar.</div>'
        html_doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Speed Dial</title>
<style>
  body {{ margin:0; font-family:sans-serif; background:#0e141b; color:#fff; }}
  .header {{ padding:20px 24px; border-bottom:1px solid #2a2f36; position:sticky; top:0; background:#0e141b; z-index:2; }}
  .header h1 {{ margin:0; font-size:28px; }}
  .header .sub {{ opacity:.7; font-size:12px; margin-top:4px; }}
  .wrap {{ padding:24px; padding-bottom:70px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(180px,1fr)); gap:16px; }}
  .card {{ display:flex; flex-direction:column; align-items:center; gap:10px; padding:18px; background:#1a1f26; border:1px solid #2f3640; border-radius:10px; text-decoration:none; color:#fff; min-height:150px; }}
  .card:hover, .card:focus {{ outline:2px solid #4da3ff; background:#232a33; }}
  .icon {{ width:64px; height:64px; border-radius:8px; background:#111; object-fit:contain; }}
  .title {{ font-size:14px; text-align:center; word-break:break-word; }}
  .url {{ font-size:11px; opacity:.6; text-align:center; word-break:break-word; }}
  .empty {{ opacity:.7; font-size:16px; padding:24px; }}
  .footer {{ position:fixed; left:0; right:0; bottom:0; padding:10px 24px; border-top:1px solid #2a2f36; background:#0e141b; font-size:12px; opacity:.85; display:flex; justify-content:space-between; }}
</style>
</head>
<body>
  <div class="header">
    <h1>Speed Dial</h1>
    <div class="sub">Saved pages</div>
  </div>
  <div class="wrap">
    <div class="grid">
      {cards_html}
    </div>
  </div>
  <div class="footer">
    <div>L1 / R1: Scroll up/down</div>
    <div>{len(items)} saved</div>
  </div>
  <script>
    // L1/R1 scroll
    let raf=0;
    function poll(){{
      const pads = navigator.getGamepads ? navigator.getGamepads() : [];
      for (const gp of pads) {{
        if(!gp) continue;
        if (gp.buttons?.[4]?.pressed) window.scrollBy({{top:-20, behavior:'auto'}});
        if (gp.buttons?.[5]?.pressed) window.scrollBy({{top:20, behavior:'auto'}});
      }}
      raf = requestAnimationFrame(poll);
    }}
    raf = requestAnimationFrame(poll);
    window.addEventListener('keydown', (e) => {{
      if (e.key === 'PageUp') {{ e.preventDefault(); window.scrollBy({{top:-300, behavior:'smooth'}}); }}
      if (e.key === 'PageDown') {{ e.preventDefault(); window.scrollBy({{top:300, behavior:'smooth'}}); }}
    }});
  </script>
</body>
</html>"""
        path.write_text(html_doc, encoding="utf-8")

    # -------------------------
    # Updates
    # -------------------------
    def _local_version(self) -> str:
        try:
            pkg = PLUGIN_DIR / "package.json"
            if pkg.exists():
                return json.loads(pkg.read_text()).get("version", "0.0.0")
        except Exception:
            pass
        return "0.0.0"

    def _version_tuple(self, v: str):
        import re
        parts = re.findall(r"\d+", v or "")
        return tuple(int(p) for p in parts) or (0,)

    async def check_update(self) -> dict:
        try:
            import ssl
            url = "https://api.github.com/repos/binarygeek119/decky-chromium/releases/latest"
            req = urllib.request.Request(url, headers={"User-Agent": "decky-chromium", "Accept": "application/vnd.github+json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except Exception:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

            tag = (data.get("tag_name") or "").strip()
            latest = tag.lstrip("v")
            current = self._local_version()
            asset_url = None
            asset_name = None
            for a in data.get("assets") or []:
                name = a.get("name", "")
                if name.endswith(".zip") and "decky-chrome" in name:
                    asset_url = a.get("browser_download_url")
                    asset_name = name
                    break
            if not asset_url and (data.get("assets") or []):
                asset_url = data["assets"][0].get("browser_download_url")
                asset_name = data["assets"][0].get("name")
            return {
                "success": True,
                "current": current,
                "latest": latest,
                "tag": tag,
                "update_available": self._version_tuple(latest) > self._version_tuple(current),
                "asset_url": asset_url,
                "asset_name": asset_name,
                "html_url": data.get("html_url"),
            }
        except Exception as e:
            decky.logger.exception(f"Update check failed: {e}")
            return {"success": False, "error": str(e), "current": self._local_version()}

    async def do_update(self) -> dict:
        try:
            info = await self.check_update()
            if not info.get("success"):
                return info
            if not info.get("update_available"):
                return {"success": True, "updated": False, "message": "Already up to date", **info}
            asset_url = info.get("asset_url")
            if not asset_url:
                return {"success": False, "error": "No release asset found", **info}

            import ssl, tempfile
            tmp = Path(tempfile.mkdtemp(prefix="decky-chrome-update-"))
            zip_path = tmp / "update.zip"
            req = urllib.request.Request(asset_url, headers={"User-Agent": "decky-chromium"})
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    zip_path.write_bytes(resp.read())
            except Exception:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
                    zip_path.write_bytes(resp.read())

            extract_dir = tmp / "extract"
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(extract_dir)

            src_root = None
            for p in [extract_dir] + list(extract_dir.rglob("plugin.json")):
                cand = p.parent if p.name == "plugin.json" else p
                if (cand / "plugin.json").exists() and (cand / "main.py").exists():
                    src_root = cand
                    break
            if not src_root:
                return {"success": False, "error": "Could not find plugin files in update package"}

            for item in src_root.iterdir():
                dst = PLUGIN_DIR / item.name
                if item.is_dir():
                    if dst.exists():
                        shutil.rmtree(dst)
                    shutil.copytree(item, dst)
                else:
                    shutil.copy2(item, dst)

            restarted = False
            try:
                subprocess.Popen(["systemctl", "restart", "plugin_loader.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                restarted = True
            except Exception as e:
                decky.logger.warning(f"Update installed but restart failed: {e}")

            return {"success": True, "updated": True, "restarted": restarted, "version": info.get("latest"), "message": "Update installed. Restarting plugin loader..." if restarted else "Update installed. Restart plugin loader manually."}
        except Exception as e:
            decky.logger.exception(f"Update failed: {e}")
            return {"success": False, "error": str(e)}
