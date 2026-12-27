import asyncio
import json
import os
import subprocess
import sys
import shutil
import urllib.request
import zipfile
import tarfile
from pathlib import Path

import decky
from settings import SettingsManager
from tab_utils.tab import create_chromium_tab, setup_chromium_tab, boot_chromium
from tab_utils.cdp import get_tab
from asyncio import sleep, create_task

PLUGIN_DIR = Path(decky.DECKY_PLUGIN_DIR)
BROWSER_SCRIPT = PLUGIN_DIR / "browser" / "main.py"
DEFAULT_PROFILE = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "browser_profile"
DEFAULT_PROFILE.mkdir(parents=True, exist_ok=True)


class Plugin:
    def __init__(self):
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
        self.browser_process = None
        self.chromium_tab = None
        self.shared_js_tab = None

    def _venv_python(self) -> Path:
        return Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "venv" / "bin" / "python"

    def _browser_python(self) -> str:
        vpy = self._venv_python()
        if vpy.exists():
            return str(vpy)
        return shutil.which("python3") or shutil.which("python") or "/usr/bin/python3"

    async def check_dependencies(self) -> dict:
        """Check python/QtWebEngine availability."""
        python = self._browser_python()
        checks = {"python": python, "venv": str(self._venv_python())}
        try:
            r = subprocess.run([python, "-c", "import PySide6; print(PySide6.__version__)"], capture_output=True, text=True, timeout=10)
            checks["pyside6"] = r.stdout.strip() if r.returncode == 0 else None
            checks["pyside6_error"] = (r.stderr or "").strip()[-500:] if r.returncode != 0 else None
        except Exception as e:
            checks["pyside6"] = None
            checks["pyside6_error"] = str(e)
        try:
            r = subprocess.run([python, "-c", "from PySide6.QtWebEngineWidgets import QWebEngineView; print('ok')"], capture_output=True, text=True, timeout=10)
            checks["qtwebengine"] = (r.stdout.strip() == "ok")
            checks["qtwebengine_error"] = (r.stderr or "").strip()[-500:] if r.returncode != 0 else None
        except Exception as e:
            checks["qtwebengine"] = False
            checks["qtwebengine_error"] = str(e)
        checks["ok"] = bool(checks.get("pyside6")) and bool(checks.get("qtwebengine"))
        return {"success": True, **checks}

    async def install_dependencies(self) -> dict:
        """Install PySide6 (QtWebEngine) into a plugin venv."""
        try:
            status = await self.check_dependencies()
            if status.get("ok"):
                return {"success": True, "already_installed": True, "status": status}

            venv_dir = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "venv"
            venv_dir.parent.mkdir(parents=True, exist_ok=True)
            vpy = venv_dir / "bin" / "python"
            output = []

            if not vpy.exists():
                cmd = [sys.executable if "python" in (sys.executable or "").lower() else (shutil.which("python3") or "python3"), "-m", "venv", str(venv_dir)]
                decky.logger.info(f"Running: {' '.join(cmd)}")
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                output.append({"cmd": " ".join(cmd), "code": r.returncode, "out": (r.stdout + "\n" + r.stderr)[-1500:]})
                if r.returncode != 0:
                    return {"success": False, "error": "Failed to create venv", "steps": output}

            # Upgrade pip
            cmd = [str(vpy), "-m", "pip", "install", "--upgrade", "pip"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            output.append({"cmd": " ".join(cmd), "code": r.returncode, "out": (r.stdout + "\n" + r.stderr)[-1000:]})

            # Install PySide6 (includes QtWebEngine wheels on many platforms)
            cmd = [str(vpy), "-m", "pip", "install", "PySide6"]
            decky.logger.info(f"Running: {' '.join(cmd)}")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            output.append({"cmd": " ".join(cmd), "code": r.returncode, "out": (r.stdout + "\n" + r.stderr)[-2000:]})

            status_after = await self.check_dependencies()
            return {
                "success": bool(status_after.get("ok")),
                "installed": bool(status_after.get("ok")),
                "status": status_after,
                "steps": output[-4:],
            }
        except Exception as e:
            decky.logger.exception(f"Dependency install failed: {e}")
            return {"success": False, "error": str(e)}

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
            except Exception as e:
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
                name = a.get("name","")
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
                "body": (data.get("body") or "")[:2000],
            }
        except Exception as e:
            decky.logger.exception(f"Update check failed: {e}")
            return {"success": False, "error": str(e), "current": self._local_version()}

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
            await self.shared_js_tab.evaluate("window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.SetVisible(true); window.CHROMIUM_TAB && window.CHROMIUM_TAB.m_browserView.SetFocus(true);")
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

            # find plugin root (contains plugin.json)
            src_root = None
            for p in [extract_dir] + list(extract_dir.rglob("plugin.json")):
                cand = p.parent if p.name == "plugin.json" else p
                if (cand / "plugin.json").exists() and (cand / "main.py").exists():
                    src_root = cand
                    break
            if not src_root:
                return {"success": False, "error": "Could not find plugin files in update package"}

            # Copy files over plugin dir (preserve runtime/settings dirs outside PLUGIN_DIR)
            for item in src_root.iterdir():
                dst = PLUGIN_DIR / item.name
                if item.is_dir():
                    if dst.exists():
                        shutil.rmtree(dst)
                    shutil.copytree(item, dst)
                else:
                    shutil.copy2(item, dst)

            # restart plugin loader
            try:
                subprocess.Popen(["systemctl", "restart", "plugin_loader.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as e:
                decky.logger.warning(f"Update installed but restart failed: {e}")
                return {"success": True, "updated": True, "restarted": False, "version": info.get("latest"), "message": "Updated. Please restart plugin loader manually."}

            return {"success": True, "updated": True, "restarted": True, "version": info.get("latest")}
        except Exception as e:
            decky.logger.exception(f"Update failed: {e}")
            return {"success": False, "error": str(e)}


    async def _main(self):
        decky.logger.info("Decky Chromium (QtWebEngine) plugin loaded")
        # Initialize embedded Steam CEF browser view (Deckcord-style)
        try:
            await self._init_chromium_tab()
        except Exception as e:
            decky.logger.error(f"Failed to init Steam CEF browser tab: {e}")

    async def _unload(self):
        decky.logger.info("Decky Chromium unloading")
        await self.stop_browser()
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

    async def _uninstall(self):
        decky.logger.info("Decky Chromium uninstalling")
        await self.stop_browser()

    # -------------------------
    # Browser lifecycle
    # -------------------------
    async def launch_browser(self, url: str = "https://www.google.com", fullscreen: bool = True) -> dict:
        """Launch the custom QtWebEngine browser."""
        try:
            if self.browser_process and self.browser_process.poll() is None:
                decky.logger.info("Browser already running")
                return {"success": True, "already_running": True, "pid": self.browser_process.pid}

            if not BROWSER_SCRIPT.exists():
                msg = f"Browser script not found: {BROWSER_SCRIPT}"
                decky.logger.error(msg)
                return {"success": False, "error": msg}

            profile = self.settings.getSetting("profile_path", str(DEFAULT_PROFILE))
            os.makedirs(profile, exist_ok=True)

            python = self._browser_python()
            cmd = [
                python, str(BROWSER_SCRIPT),
                "--url", url,
                "--profile", profile,
            ]
            if not fullscreen:
                cmd.append("--no-fullscreen")

            env = os.environ.copy()
            # Ensure we target the active graphical session
            if not env.get("DISPLAY"):
                env["DISPLAY"] = ":0"
            # Prefer deck user runtime
            if not env.get("XDG_RUNTIME_DIR") or not os.path.exists(env.get("XDG_RUNTIME_DIR","")):
                for uid in ("1000", str(os.getuid())):
                    p = f"/run/user/{uid}"
                    if os.path.exists(p):
                        env["XDG_RUNTIME_DIR"] = p
                        break

            rdir = env.get("XDG_RUNTIME_DIR","")
            # Prefer gamescope wayland socket if present (Gaming Mode)
            if rdir and os.path.isdir(rdir):
                for name in sorted(os.listdir(rdir)):
                    if name.startswith("gamescope") and name.startswith("gamescope-") and "." not in name and not name.endswith(".lock"):
                        env.setdefault("WAYLAND_DISPLAY", name)
                        break
                if not env.get("WAYLAND_DISPLAY"):
                    for name in sorted(os.listdir(rdir)):
                        if name.startswith("wayland-") and not name.endswith(".lock"):
                            env["WAYLAND_DISPLAY"] = name
                            break

            # XWayland is the most reliable for visibility in Gaming Mode
            env.setdefault("QT_QPA_PLATFORM", "xcb")
            env.setdefault("DISPLAY", ":0")

            if not env.get("XAUTHORITY"):
                for candidate in ("/home/deck/.Xauthority", os.path.expanduser("~/.Xauthority")):
                    if os.path.exists(candidate):
                        env["XAUTHORITY"] = candidate
                        break

            launch_cmd = cmd
            # If plugin loader runs as root, launch as deck user
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                decky_user = os.environ.get("DECKY_USER") or "deck"
                launch_cmd = ["sudo", "-u", decky_user, "-H", "env"] + [f"{k}={v}" for k,v in env.items() if k in ("DISPLAY","XAUTHORITY","XDG_RUNTIME_DIR","WAYLAND_DISPLAY","QT_QPA_PLATFORM","HOME")] + cmd
                # ensure HOME
                if not any(x.startswith("HOME=") for x in launch_cmd):
                    launch_cmd.insert(-len(cmd), f"HOME=/home/{decky_user}")

            decky.logger.info(f"Launching browser: {' '.join(launch_cmd)}")
            self.browser_process = subprocess.Popen(
                launch_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
            )
            # Give it a moment to fail fast (missing deps etc.)
            try:
                await asyncio.sleep(0.8)
            except Exception:
                pass
            if self.browser_process.poll() is not None:
                err = b""
                try:
                    err = (self.browser_process.stderr.read() or b"")[-2000:]
                except Exception:
                    pass
                msg = err.decode("utf-8", errors="ignore").strip() or f"Browser exited with code {self.browser_process.returncode}"
                decky.logger.error(f"Browser failed to start: {msg}")
                self.browser_process = None
                return {"success": False, "error": msg}
            return {"success": True, "pid": self.browser_process.pid}
        except Exception as e:
            decky.logger.exception(f"Failed to launch browser: {e}")
            return {"success": False, "error": str(e)}

    async def stop_browser(self) -> dict:
        """Stop the browser if running."""
        try:
            if not self.browser_process:
                return {"success": True, "running": False}
            if self.browser_process.poll() is None:
                self.browser_process.terminate()
                try:
                    self.browser_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.browser_process.kill()
            self.browser_process = None
            return {"success": True, "running": False}
        except Exception as e:
            decky.logger.exception(f"Failed to stop browser: {e}")
            return {"success": False, "error": str(e)}

    async def browser_status(self) -> dict:
        running = bool(self.browser_process and self.browser_process.poll() is None)
        return {
            "success": True,
            "running": running,
            "pid": self.browser_process.pid if running else None,
            "profile_path": self.settings.getSetting("profile_path", str(DEFAULT_PROFILE)),
            "widevine_installed": self._widevine_installed(),
        }

    async def set_home_url(self, url: str) -> dict:
        self.settings.setSetting("home_url", url)
        return {"success": True, "home_url": url}

    async def get_home_url(self) -> dict:
        return {"success": True, "home_url": self.settings.getSetting("home_url", "https://www.google.com")}

    # -------------------------
    # Widevine
    # -------------------------
    def _widevine_target_dir(self) -> Path:
        # QtWebEngine looks in profile's WidevineCdm directory (common location)
        profile = Path(self.settings.getSetting("profile_path", str(DEFAULT_PROFILE)))
        return profile / "WidevineCdm"

    def _widevine_installed(self) -> bool:
        d = self._widevine_target_dir()
        # Check common indicators
        return any(d.rglob("libwidevinecdm*.so")) or any(d.rglob("manifest.json"))

    async def widevine_status(self) -> dict:
        d = self._widevine_target_dir()
        return {
            "success": True,
            "installed": self._widevine_installed(),
            "path": str(d),
        }

    async def install_widevine(self) -> dict:
        """
        Install Widevine CDM into the browser profile.
        Downloads Chrome stable deb and extracts Widevine.
        """
        try:
            target = self._widevine_target_dir()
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

            # Extract deb (ar archive) then data.tar.*
            # ar format: !<arch>\n then entries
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

            # Extract only Widevine files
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

            # cleanup big files
            try: deb_path.unlink()
            except: pass

            if not copied:
                return {"success": False, "error": "Widevine files not found in Chrome package", "path": str(target)}

            decky.logger.info(f"Widevine installed to {target}: {copied}")
            return {"success": True, "installed": True, "path": str(target), "files": copied}
        except Exception as e:
            decky.logger.exception(f"Widevine install failed: {e}")
            return {"success": False, "error": str(e)}

    async def uninstall_widevine(self) -> dict:
        try:
            d = self._widevine_target_dir()
            if d.exists():
                shutil.rmtree(d)
            return {"success": True, "installed": False}
        except Exception as e:
            decky.logger.exception(f"Widevine uninstall failed: {e}")
            return {"success": False, "error": str(e)}

    # -------------------------
    # UI settings
    # -------------------------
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

