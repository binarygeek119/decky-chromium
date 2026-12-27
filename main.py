import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4
import aiohttp
import aiohttp.web
import aiohttp.web_middlewares
import decky_plugin
try:
    from injector import get_tab, get_gamepadui_tab, Tab
except ModuleNotFoundError:
    from decky_loader.injector import get_tab, get_gamepadui_tab, Tab
try:
    from settings import SettingsManager
except ModuleNotFoundError:
    from decky_loader.settings import SettingsManager
from typing import Dict, TypedDict

settingsDir = os.environ["DECKY_PLUGIN_SETTINGS_DIR"]

settingManagers = {
    'settings': SettingsManager(name="settings", settings_directory=settingsDir),
    'favorites': SettingsManager(name="favorites", settings_directory=settingsDir),
    'history': SettingsManager(name="history", settings_directory=settingsDir)
}

tabs: Dict[str, Tab] = {}
class Plugin:
    async def _run_speeddial_server(self):
        # Launch speeddial/server.py (serves /speeddial.html and /api/favorites)
        import subprocess, sys
        server_py = os.path.join(decky_plugin.DECKY_PLUGIN_DIR, "speeddial", "server.py")
        if not os.path.exists(server_py):
            decky_plugin.logger.error(f"SpeedDial server not found: {server_py}")
            return
        env = os.environ.copy()
        env["DECKY_PLUGIN_SETTINGS_DIR"] = settingsDir
        try:
            self.speeddial_process = subprocess.Popen(
                [sys.executable, server_py],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            decky_plugin.logger.info(f"SpeedDial server started (pid={self.speeddial_process.pid}) at http://localhost/speeddial.html")
            while True:
                if self.speeddial_process.poll() is not None:
                    decky_plugin.logger.error(f"SpeedDial server exited with code {self.speeddial_process.returncode}")
                    break
                await asyncio.sleep(5)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            decky_plugin.logger.error(f"SpeedDial server failed: {e}")
        finally:
            try:
                if getattr(self, "speeddial_process", None) and self.speeddial_process.poll() is None:
                    self.speeddial_process.terminate()
            except Exception:
                pass

    def _ensure_speeddial_service(self):
        import subprocess, sys
        server_py = os.path.join(decky_plugin.DECKY_PLUGIN_DIR, "speeddial", "server.py")
        service_name = "decky-chromium-speeddial.service"
        service_path = f"/etc/systemd/system/{service_name}"
        service = f'''[Unit]
Description=Decky Chromium SpeedDial web server
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 {server_py}
WorkingDirectory={os.path.join(decky_plugin.DECKY_PLUGIN_DIR, "speeddial")}
Restart=on-failure
RestartSec=2
User=root

[Install]
WantedBy=multi-user.target
'''
        try:
            if not os.path.exists(server_py):
                decky_plugin.logger.error(f"SpeedDial server missing: {server_py}")
                return
            needs_reload = False
            if not os.path.exists(service_path):
                with open(service_path, "w", encoding="utf-8") as f:
                    f.write(service)
                needs_reload = True
                decky_plugin.logger.info(f"Installed {service_name}")
            else:
                try:
                    existing = open(service_path, "r", encoding="utf-8").read()
                except Exception:
                    existing = ""
                if existing != service:
                    with open(service_path, "w", encoding="utf-8") as f:
                        f.write(service)
                    needs_reload = True
                    decky_plugin.logger.info(f"Updated {service_name}")
            if needs_reload:
                subprocess.run(["systemctl", "daemon-reload"], check=False)
                subprocess.run(["systemctl", "enable", service_name], check=False)
            r = subprocess.run(["systemctl", "is-active", service_name], capture_output=True, text=True)
            if (r.stdout or "").strip() != "active":
                subprocess.run(["systemctl", "start", service_name], check=False)
                decky_plugin.logger.info(f"Started {service_name}")
        except Exception as e:
            decky_plugin.logger.error(f"Failed to ensure SpeedDial service: {e}")

    async def _main(self):
        decky_plugin.logger.info("Starting Plugin")
        self.load_client_script(self)
        try:
            Plugin._ensure_speeddial_service(self)
        except Exception as e:
            decky_plugin.logger.error(f"SpeedDial service setup failed: {e}")
        self.ws_server = WSServer()
        self.ws_server.plugin = self
        self.tasks = [asyncio.create_task(self.ws_server.run(), name='ws_server')]
        # SpeedDial is served by systemd (decky-chromium-speeddial.service).

    def _config_dir(self):
        d = os.path.join(os.path.expanduser("~"), ".config", "decky-chromium")
        os.makedirs(d, exist_ok=True)
        return d

    def _speed_dial_file(self):
        return os.path.join(self._config_dir(), "speeddial.json")

    def _thumb_dir(self):
        d = os.path.join(decky_plugin.DECKY_PLUGIN_DIR, "speeddial", "thumbs")
        os.makedirs(d, exist_ok=True)
        return d

    def _thumb_name_for_url(self, url):
        import hashlib, re
        h = hashlib.sha1((url or "").encode("utf-8")).hexdigest()[:16]
        return h + ".png"

    async def save_favorite_thumbnail(self, url="", name=""):
        try:
            if not url:
                return {"success": False, "error": "missing url"}
            import urllib.request, urllib.parse, ssl
            thumb_name = self._thumb_name_for_url(url)
            thumb_path = os.path.join(self._thumb_dir(), thumb_name)
            # screenshot service
            shot_url = "https://image.thum.io/get/width/640/crop/360/noanimate/" + url
            req = urllib.request.Request(shot_url, headers={"User-Agent": "decky-chromium"})
            def _dl():
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        data = resp.read()
                except Exception:
                    ctx = ssl.create_default_context()
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
                        data = resp.read()
                if not data:
                    raise Exception("empty response")
                with open(thumb_path, "wb") as f:
                    f.write(data)
                return len(data)
            size = await asyncio.to_thread(_dl)
            return {"success": True, "path": thumb_path, "name": thumb_name, "url": f"/thumbs/{thumb_name}", "size": size}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _speed_dial_html_path(self):
        return os.path.join(self._config_dir(), "speeddial.html")

    def _flatten_favorites(self, node, prefix=""):
        items = []
        if not isinstance(node, dict):
            return items
        for key, value in node.items():
            if isinstance(value, str) and key.endswith("_P"):
                name = key[:-2]
                items.append({"title": name, "url": value})
            elif isinstance(value, dict):
                # folder
                items.extend(self._flatten_favorites(value, prefix))
        return items

    def _load_speed_dial(self):
        # Pull from favorites
        try:
            favs = settingManagers.get('favorites')
            if favs:
                favs.read()
                data = favs.settings if isinstance(favs.settings, dict) else {}
                items = self._flatten_favorites(data)
                # de-dupe by url
                seen = set()
                out = []
                for it in items:
                    u = it.get("url")
                    if not u or u in seen:
                        continue
                    seen.add(u)
                    out.append(it)
                if out:
                    return out
        except Exception as e:
            decky_plugin.logger.error(f"Failed to load favorites for speed dial: {e}")

        # fallback to legacy speeddial.json
        p = self._speed_dial_file()
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return []

    def _save_speed_dial(self, items):
        p = self._speed_dial_file()
        with open(p, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2)

    def _write_speed_dial_html(self):
        items = self._load_speed_dial()
        import html as _html
        from urllib.parse import urlparse
        cards = []
        for item in items:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url", "")).strip()
            if not url:
                continue
            title = str(item.get("title") or url)
            try:
                host = urlparse(url).hostname or url
            except Exception:
                host = url
            favicon = f"https://www.google.com/s2/favicons?domain={host}&sz=128"
            cards.append(f"""
            <a class=\"card\" href=\"{_html.escape(url)}\">
              <img class=\"icon\" src=\"{_html.escape(favicon)}\" alt=\"\">
              <div class=\"title\">{_html.escape(title)}</div>
              <div class=\"url\">{_html.escape(url)}</div>
            </a>""")
        cards_html = "\n".join(cards) if cards else '<div class="empty">No saved pages yet.</div>'
        doc = f"""<!doctype html>
<html>
<head>
<meta charset=\"utf-8\" />
<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
<title>Speed Dial</title>
<style>
  body {{ margin:0; font-family:Arial, sans-serif; background: radial-gradient(ellipse at top, #2a475e 0%, #1b2838 45%, #141b24 100%); color:#c7d5e0; }}
  .header {{ padding:20px 28px; border-bottom:1px solid #000; position:sticky; top:0; background: linear-gradient(90deg,#171a21 0%, #1b2838 100%); z-index:2; }}
  .header h1 {{ margin:0; font-size:32px; color:#fff; font-weight:300; letter-spacing:.5px; }}
  .header .sub {{ color:#66c0f4; font-size:13px; margin-top:6px; text-transform:uppercase; letter-spacing:1px; }}
  .wrap {{ padding:24px; padding-bottom:70px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(180px,1fr)); gap:16px; }}
  .card {{ display:flex; flex-direction:column; align-items:center; gap:10px; padding:18px; background:linear-gradient(180deg, rgba(42,71,94,.9) 0%, rgba(22,32,45,.95) 100%); border:1px solid rgba(0,0,0,.35); box-shadow:0 0 8px rgba(0,0,0,.35); text-decoration:none; color:#fff; min-height:150px; }}
  .card:hover, .card:focus {{ outline:1px solid #66c0f4; filter:brightness(1.08); transform:translateY(-2px); }}
  .icon {{ width:64px; height:64px; border-radius:8px; background:#111; object-fit:contain; }}
  .title {{ font-size:14px; text-align:center; word-break:break-word; }}
  .url {{ font-size:11px; opacity:.6; text-align:center; word-break:break-word; }}
  .empty {{ opacity:.7; font-size:16px; padding:24px; }}
  .footer {{ position:fixed; left:0; right:0; bottom:0; padding:10px 28px; border-top:1px solid #000; background:rgba(23,26,33,.96); font-size:12px; color:#8f98a0; display:flex; justify-content:space-between; }}
</style>
</head>
<body>
  <div class=\"header\">
    <h1>Speed Dial</h1>
    <div class=\"sub\">Favorites</div>
  </div>
  <div class=\"wrap\">
    <div class=\"grid\">
      {cards_html}
    </div>
  </div>
  <div class=\"footer\">
    <div>L1 / R1: Scroll up/down</div>
    <div>{len(items)} saved</div>
  </div>
  <script>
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
        path = self._speed_dial_html_path()
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
        return path

    async def get_speed_dial(self):
        items = self._load_speed_dial()
        return {"success": True, "items": items}

    async def add_speed_dial(self, url, title=""):
        url = (url or "").strip()
        if not url:
            return {"success": False, "error": "URL required"}
        items = self._load_speed_dial()
        if not any(isinstance(i, dict) and i.get("url") == url for i in items):
            items.append({"url": url, "title": (title or url).strip()})
            self._save_speed_dial(items)
        self._write_speed_dial_html()
        return {"success": True, "items": items}

    async def remove_speed_dial(self, url):
        url = (url or "").strip()
        items = self._load_speed_dial()
        items = [i for i in items if not (isinstance(i, dict) and i.get("url") == url)]
        self._save_speed_dial(items)
        self._write_speed_dial_html()
        return {"success": True, "items": items}

    async def get_speed_dial_url(self):
        self._write_speed_dial_html()
        return {"success": True, "url": "http://localhost/speeddial.html"}

    def _local_version(self):
        try:
            pkg_path = os.path.join(os.path.dirname(__file__), "package.json")
            if os.path.exists(pkg_path):
                with open(pkg_path, "r") as f:
                    return json.load(f).get("version", "0.0.0")
        except Exception:
            pass
        return "0.0.0"

    def _version_tuple(self, v):
        import re
        parts = re.findall(r"\d+", str(v or ""))
        return tuple(int(p) for p in parts) or (0,)

    async def check_update(self):
        try:
            import urllib.request, ssl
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
            for a in (data.get("assets") or []):
                name = a.get("name", "")
                if name.endswith(".zip"):
                    asset_url = a.get("browser_download_url")
                    break
            return {
                "success": True,
                "current": current,
                "latest": latest,
                "tag": tag,
                "update_available": self._version_tuple(latest) > self._version_tuple(current),
                "asset_url": asset_url,
            }
        except Exception as e:
            return {"success": False, "error": str(e), "current": self._local_version()}

    async def do_update(self):
        try:
            import urllib.request, ssl, tempfile, zipfile, shutil, subprocess
            info = await self.check_update()
            if not info.get("success"):
                return info
            if not info.get("update_available"):
                return {"success": True, "updated": False, "message": "Already up to date", **info}
            asset_url = info.get("asset_url")
            if not asset_url:
                return {"success": False, "error": "No release asset found", **info}
            tmp = tempfile.mkdtemp(prefix="decky-chrome-update-")
            zip_path = os.path.join(tmp, "update.zip")
            req = urllib.request.Request(asset_url, headers={"User-Agent": "decky-chromium"})
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    data = resp.read()
            except Exception:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
                    data = resp.read()
            with open(zip_path, "wb") as f:
                f.write(data)
            extract_dir = os.path.join(tmp, "extract")
            os.makedirs(extract_dir, exist_ok=True)
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(extract_dir)
            src_root = None
            for root, dirs, files in os.walk(extract_dir):
                if "plugin.json" in files and "main.py" in files:
                    src_root = root
                    break
            if not src_root:
                return {"success": False, "error": "Could not find plugin files in update package"}
            plugin_dir = os.path.dirname(__file__)
            for name in os.listdir(src_root):
                s = os.path.join(src_root, name)
                d = os.path.join(plugin_dir, name)
                if os.path.isdir(s):
                    if os.path.exists(d):
                        shutil.rmtree(d)
                    shutil.copytree(s, d)
                else:
                    shutil.copy2(s, d)
            restarted = False
            try:
                subprocess.Popen(["systemctl", "restart", "plugin_loader.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                restarted = True
            except Exception as e:
                decky_plugin.logger.warning(f"Update installed but restart failed: {e}")
            return {"success": True, "updated": True, "restarted": restarted, "version": info.get("latest")}
        except Exception as e:
            decky_plugin.logger.error(f"Update failed: {e}")
            return {"success": False, "error": str(e)}

    def _steam_widevine_dir(self):
        return os.path.join(os.path.expanduser("~"), ".local", "share", "Steam", "config", "widevine")

    async def widevine_status(self):
        d = self._steam_widevine_dir()
        installed = os.path.exists(os.path.join(d, "libwidevinecdm.so")) or os.path.exists(os.path.join(d, "manifest.json"))
        return {"installed": installed, "path": d}

    async def install_widevine(self):
        try:
            import urllib.request, zipfile, tarfile, shutil, tempfile, ssl
            target = self._steam_widevine_dir()
            os.makedirs(target, exist_ok=True)
            url = "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb"
            tmp = tempfile.mkdtemp(prefix="decky-widevine-")
            deb_path = os.path.join(tmp, "chrome.deb")
            req = urllib.request.Request(url, headers={"User-Agent": "decky-chromium"})
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = resp.read()
            except Exception:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=180, context=ctx) as resp:
                    data = resp.read()
            with open(deb_path, "wb") as f:
                f.write(data)

            # extract ar
            with open(deb_path, "rb") as f:
                b = f.read()
            if not b.startswith(b"!<arch>\n"):
                return {"success": False, "error": "Not an ar archive"}
            pos = 8
            data_tar = None
            while pos + 60 <= len(b):
                header = b[pos:pos+60]
                name = header[0:16].decode("utf-8", errors="ignore").strip()
                size = int(header[48:58].decode("utf-8", errors="ignore").strip() or "0")
                pos += 60
                payload = b[pos:pos+size]
                if name.startswith("data.tar"):
                    data_tar = os.path.join(tmp, name)
                    with open(data_tar, "wb") as f:
                        f.write(payload)
                pos += size
                if pos % 2 == 1:
                    pos += 1
            if not data_tar:
                return {"success": False, "error": "data.tar not found"}
            mode = "r:xz" if data_tar.endswith(".xz") else "r:gz" if data_tar.endswith(".gz") else "r:*"
            extract_dir = os.path.join(tmp, "extract")
            os.makedirs(extract_dir, exist_ok=True)
            with tarfile.open(data_tar, mode) as tf:
                for m in tf.getmembers():
                    if "WidevineCdm" in m.name and m.isfile():
                        tf.extract(m, extract_dir)
            copied = []
            for root, dirs, files in os.walk(extract_dir):
                for name in files:
                    if name in ("libwidevinecdm.so", "manifest.json", "LICENSE", "LICENSE.txt") or name.startswith("libwidevinecdm"):
                        shutil.copy2(os.path.join(root, name), os.path.join(target, name))
                        copied.append(name)
            shutil.rmtree(tmp, ignore_errors=True)
            if not copied:
                return {"success": False, "error": "Widevine files not found"}
            return {"success": True, "installed": True, "path": target, "files": copied}
        except Exception as e:
            decky_plugin.logger.error(f"Widevine install failed: {e}")
            return {"success": False, "error": str(e)}

    async def _unload(self):
        decky_plugin.logger.info("Unloading plugin")

        for task in self.tasks:
            decky_plugin.logger.info(f"cancelling {task}")
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                decky_plugin.logger.info(f"Task {task} cancelled")

        decky_plugin.logger.info('Plugin unloaded')

    async def load(self, manager):
        settingManagers[manager].read()
        return settingManagers[manager].settings

    async def save_data(self, manager, data):
        settingManagers[manager].settings = data
        settingManagers[manager].commit()
    
    async def save_setting(self, key: str, value):
        settingManagers['settings'].setSetting(key, value)

    async def set_main_tab(self, frontend_id):
        tab = await get_gamepadui_tab()
        decky_plugin.logger.info(f'Got main tab with frontend id {frontend_id}: {tab.ws_url}')
        tabs[frontend_id] = tab
        port = await self.ws_server.getPort()
        return { 'key': self.ws_server.generate_api_key(frontend_id), 'port': port }

    async def setup_target(self, frontend_id):
        try: 
            tab = await get_tab(f'data:text/plain,{frontend_id}')
        except ValueError:
            msg = f"Couldn't fint tab with frontend id {frontend_id}"
            decky_plugin.logger.error(msg)
            raise ValueError(msg)
            
        decky_plugin.logger.info(f'Got tab with frontend id {frontend_id}: {tab.ws_url}')
        tabs[frontend_id] = tab
        
        self.tasks.append(asyncio.create_task(self.auto_inject_target(self, tab, frontend_id), name=f'cdp_{frontend_id}'))
        return str(tab.id)

    async def add_client_script(self, tab: Tab, frontend_id):
        if (self.client_js):
            port = await self.ws_server.getPort()
            key = self.ws_server.generate_api_key(frontend_id)
            js = f"const id = '{frontend_id}'; const key = '{key}'; const port = '{port}'; {self.client_js}"
            await tab._send_devtools_cmd({
                "method": "Page.addScriptToEvaluateOnNewDocument",
                "params": {
                    "source": js,
                    "runImmediately": True
                }
            }, True)
            await tab._send_devtools_cmd({
                "method": "Page.enable",
            }, True)

    async def auto_inject_target(self, tab: Tab, frontend_id):
        already_removed = False
        while frontend_id in tabs:
            tab = tabs[frontend_id]

            try:
                await tab.open_websocket()
                decky_plugin.logger.info(f'Connected cdp ws {tab.ws_url}')
                await self.add_client_script(self, tab, frontend_id)
                # Decky 4 reads the socket itself, so reading tab.websocket here fails
                async for message_data in tab.listen_for_message():
                    if (message_data.get("method") == "Inspector.detached" and message_data.get("params", {}).get("reason") == "target_closed"):
                        decky_plugin.logger.info(f"Target closed detected for {frontend_id}, removing tab")
                        del self.ws_server.api_keys[frontend_id]
                        await tab.close_websocket()
                        tabs.pop(frontend_id, None)
                        already_removed = True
                        break
                    
            except (aiohttp.ClientConnectionError, aiohttp.WSServerHandshakeError, ValueError) as e:
                decky_plugin.logger.info(f"Target cdp ws {tab.ws_url} error: {e}")
            except Exception as e:
                decky_plugin.logger.info(f"Error: {e}")
            finally:
                try:
                    await tab.close_websocket()
                except:
                    pass

            if already_removed:
                return

            decky_plugin.logger.info(f'Problem with cdp ws {tab.ws_url} connection. Will auto reconnect if target still exists')
            await asyncio.sleep(5)
        decky_plugin.logger.info(f'Target {tab.ws_url} no longer exists, will not reconnect ')
        
    async def execute_in_target(self, frontendId, code, run_async=False):
        return await tabs[frontendId].evaluate_js(code, run_async)
        
    def load_client_script(self):
        try:
            with open(os.path.join(decky_plugin.DECKY_PLUGIN_DIR, 'client.js'), 'r', encoding='utf-8') as file:
                self.client_js = file.read()
        except FileNotFoundError:
            decky_plugin.logger.error("Error getting client js. File not found")
        except IOError:
            decky_plugin.logger.error("Error getting client js")

class ClientTarget(TypedDict):
    target_id: str
    connection: aiohttp.web.WebSocketResponse
    watch: bool
class WSServer:
    def __init__(self):
        self.connection_id = 0
        self.client_targets: Dict[str, ClientTarget] = {}
        self.main_target = None
        self.api_keys = {}
        self.port = 51212
        self.started = False

    def generate_api_key(self, target_id):
        api_key = str(uuid4())
        self.api_keys[target_id] = api_key
        return api_key

    async def handle_websocket(self, request):
        try:
            api_key = request.query.get('api_key')
            if not api_key or not any(key == api_key for key in self.api_keys.values()):
                decky_plugin.logger.info(f"WebSocket connection refused due to invalid API key.")
                raise aiohttp.web.HTTPUnauthorized(reason='Invalid API key')

            ws = aiohttp.web.WebSocketResponse()
            await ws.prepare(request)

        except aiohttp.web.HTTPUnauthorized as e:
            return aiohttp.web.Response(status=401, text=str(e))

        except Exception as e:
            decky_plugin.logger.error(f"Error during WebSocket preparation or API key validation: {e}")
            return aiohttp.web.Response(status=500, text='Internal Server Error')

        self.connection_id += 1
        id = self.connection_id
        decky_plugin.logger.info(f"Client connected to WebSocket. Assigned id: {id}")

        try:
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        # decky_plugin.logger.info(f"Received message from {id}: {data}")
                        
                        msg_id = data.get('msgId')
                        server_message_type = data.get('type')
                        if data.get('response'):
                            await ws.send_str(self.server_error(msg_id, 'Unacceptable field'))
                        if server_message_type == "register":
                            await self.handle_register(ws, data)
                        else:
                            from_target_id = self.find_from_target_id(ws)
                            if server_message_type == "broadcastClients":
                                await self.handle_broadcast_clients(data, from_target_id)
                            elif server_message_type == "sendToTarget":
                                await self.handle_send_to_target(data, from_target_id)
                            elif server_message_type == "sendToMain":
                                await self.handle_send_to_main(data, from_target_id)
                            elif server_message_type == "watchConnection":
                                await self.handle_watch(data, from_target_id)
                            else:
                                await ws.send_str(self.server_error(msg_id, "Unknown server message type"))

                    except json.JSONDecodeError:
                        await ws.send_str(self.server_error(msg_id, "Invalid JSON format"))

                    except ValueError as e:
                        await ws.send_str(self.server_error(msg_id, str(e)))

        except Exception as e:
            decky_plugin.logger.error(f"Error handling message from {id}: {e}")

        finally:
            await self.on_connection_close(ws)
            decky_plugin.logger.info(f"WebSocket connection with client {id} closed.")
        return ws

    async def handle_register(self, connection, recieved):
        if 'targetType' not in recieved:
            raise ValueError("Missing required field: 'targetType'")
        if 'targetId' not in recieved or not recieved['targetId'].strip():
            raise ValueError("Missing required field: 'targetId'")

        target_type = recieved['targetType']
        target_id = recieved['targetId'].strip()

        if target_id not in tabs:
            raise ValueError(f'Unrecognized target')
        if target_type == "client":
            self.client_targets[target_id] = {'target_id': target_id, 'connection': connection}
            decky_plugin.logger.info(f"Registered client target: {target_id}")
        elif target_type == "main":
            self.main_target = {'target_id': target_id, 'connection': connection}
            decky_plugin.logger.info(f"Registered main target: {target_id}")
        else:
            raise ValueError(f"Invalid targetType")
        await connection.send_str(self.server_success(recieved.get('msgId'), 'Registration successful'))

    async def handle_broadcast_clients(self, recieved, from_id):
        if 'mainId' not in recieved:
            raise ValueError("Missing required field: 'mainId'")

        main_id = recieved['mainId']
        if self.main_target is None or main_id != self.main_target['target_id']:
            raise ValueError("Invalid mainId")

        for client_id, client in self.client_targets.items():
            await client['connection'].send_str(self.get_send_msg(recieved, from_id))

    async def handle_send_to_target(self, recieved, from_id):
        if 'toTargetId' not in recieved:
            raise ValueError("Missing required field: 'toTargetId'")

        to_target_id = recieved['toTargetId']
        target = self.client_targets.get(to_target_id) or (self.main_target if self.main_target and self.main_target['target_id'] == to_target_id else None)
        
        if target is None:
            raise ValueError("Invalid toTargetId")
        try:
            await target['connection'].send_str(self.get_send_msg(recieved, from_id))
        except Exception as e:
            decky_plugin.logger.info(f'dsff: {e}')

    async def handle_send_to_main(self, recieved, from_id):
        if self.main_target is None: 
            raise ValueError('Main target has not yet been registered')
        await self.main_target['connection'].send_str(self.get_send_msg(recieved, from_id))

    async def handle_watch(self, recieved, from_id):
        if not from_id == self.main_target['target_id']:
            raise ValueError('Only main target can watch other connections')
        if 'idToWatch' not in recieved:
            raise ValueError("Missing required field: 'idToWatch'")
        self.client_targets[recieved['idToWatch']]['watch'] = True
        
    async def on_connection_close(self, connection):
        for id, client in list(self.client_targets.items()):
            if client['connection'] == connection:
                del self.client_targets[id]
                if client['watch']:
                    await self.main_target['connection'].send_str(self.get_send_msg({'message': {'messageType': 'connectionClosed', 'data': {'targetId': id}}}, 'server'))

    def get_send_msg(self, recieved, from_id):
        if 'message' not in recieved:
            raise ValueError("Missing required field: 'message'")
        message = recieved['message']
        if 'messageType' not in message:
            raise ValueError("Message field missing required field: 'messageType'")
        if 'data' not in message:
            raise ValueError("Message field missing required field: 'data'")
        return json.dumps({"messageType": message['messageType'], "data": message['data'], 'fromTargetId': from_id})
    
    def server_response(self, msg_id, result, message):
        return json.dumps({"msgId": msg_id, "response": {"result": result, "message": message }})

    def server_success(self, msg_id, message):
        return self.server_response(msg_id, 'success', message)
    
    def server_error(self, msg_id, message):
        return self.server_response(msg_id, 'error', message)

    def find_from_target_id(self, connection):
        if self.main_target and self.main_target['connection'] == connection:
            return self.main_target['target_id']

        for target_id, target_info in self.client_targets.items():
            if target_info['connection'] == connection:
                return target_id
        raise ValueError('Sender must be registered first')
    
    async def handle_speeddial(self, request):
        # Serve the generated speed dial page
        try:
            plugin = getattr(self, "plugin", None)
            if plugin:
                plugin._write_speed_dial_html()
                path = plugin._speed_dial_html_path()
                return aiohttp.web.FileResponse(path)
        except Exception as e:
            return aiohttp.web.Response(text=f"SpeedDial error: {e}", status=500)
        return aiohttp.web.Response(text="SpeedDial not available", status=404)

    async def init_websocket_app(self):
        app = aiohttp.web.Application()
        app.router.add_get('/ws', self.handle_websocket)
        app.router.add_get('/speeddial', self.handle_speeddial)
        app.router.add_get('/speeddial.html', self.handle_speeddial)
        return app

    async def run(self):
        try:
            decky_plugin.logger.info("Starting WebSocket server...")
            app = await self.init_websocket_app()
            runner = aiohttp.web.AppRunner(app)
            await runner.setup()
            while True:
                try:
                    site = aiohttp.web.TCPSite(runner, 'localhost', self.port)
                    await site.start()
                    break
                except OSError:
                    decky_plugin.logger.info(f"Port {self.port} is in use, trying the next one...")
                    self.port += 1
            decky_plugin.logger.info(f"WebSocket server is running on port {self.port}.")
            self.started = True
            
            while True:
                await asyncio.sleep(3600)
        except asyncio.CancelledError:
            decky_plugin.logger.info("WebSocket server task was cancelled.")
        except Exception as e:
            decky_plugin.logger.info(f"WebSocket server encountered an error: {e}")
        finally:
            await runner.cleanup()
            decky_plugin.logger.info("WebSocket server has ended.")
            
    async def getPort(self):
        while not self.started:
            await asyncio.sleep(1)
        return self.port