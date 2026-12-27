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

PLUGIN_DIR = Path(decky.DECKY_PLUGIN_DIR)
BROWSER_SCRIPT = PLUGIN_DIR / "browser" / "main.py"
DEFAULT_PROFILE = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "browser_profile"
DEFAULT_PROFILE.mkdir(parents=True, exist_ok=True)


class Plugin:
    def __init__(self):
        self.settings = SettingsManager(name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR)
        self.browser_process = None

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

    async def _main(self):
        decky.logger.info("Decky Chromium (QtWebEngine) plugin loaded")

    async def _unload(self):
        decky.logger.info("Decky Chromium unloading")
        await self.stop_browser()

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
            # Helpful on SteamOS / gamescope sessions
            env.setdefault("QT_QPA_PLATFORM", "xcb")

            decky.logger.info(f"Launching browser: {' '.join(cmd)}")
            self.browser_process = subprocess.Popen(
                cmd,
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
        Uses Google's Widevine CDM package for Linux x64.
        """
        try:
            target = self._widevine_target_dir()
            target.mkdir(parents=True, exist_ok=True)

            # Widevine CDM versions manifest (Chrome component update style) is fiddly;
            # use the well-known public package URL for linux x64.
            # If this URL changes, we can update it.
            url = "https://dl.google.com/widevine-cdm/4.10.2891.0-linux-x64.zip"
            zip_path = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "widevine.zip"

            decky.logger.info(f"Downloading Widevine from {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "decky-chrome"})
            data = None
            # Try normal SSL first, then fallback (SteamOS python certs can be missing)
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = resp.read()
            except Exception as e:
                decky.logger.warning(f"Widevine download SSL/default failed, retrying with fallback: {e}")
                import ssl
                ctx = ssl.create_default_context()
                try:
                    import certifi
                    ctx = ssl.create_default_context(cafile=certifi.where())
                except Exception:
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
                    data = resp.read()
            zip_path.write_bytes(data)

            # Extract
            extract_dir = Path(decky.DECKY_PLUGIN_RUNTIME_DIR) / "widevine_extract"
            if extract_dir.exists():
                shutil.rmtree(extract_dir)
            extract_dir.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(extract_dir)

            # Copy relevant files into target
            # The zip usually contains libwidevinecdm.so and manifest.json (sometimes under a folder)
            copied = []
            for root, dirs, files in os.walk(extract_dir):
                for name in files:
                    if name in ("libwidevinecdm.so", "manifest.json", "LICENSE.txt") or name.startswith("libwidevine"):
                        src = Path(root) / name
                        dst = target / name
                        shutil.copy2(src, dst)
                        copied.append(name)

            # Also copy manifest.json if nested
            if not (target / "manifest.json").exists():
                for mf in extract_dir.rglob("manifest.json"):
                    shutil.copy2(mf, target / "manifest.json")
                    copied.append("manifest.json")
                    break

            if not copied:
                return {"success": False, "error": "Widevine files not found in downloaded package", "path": str(target)}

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

