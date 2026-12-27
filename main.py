import os
import subprocess
import asyncio
import shutil
import json
import urllib.request
import urllib.error
import tempfile
import zipfile
import decky

class Plugin:
    GITHUB_API_URL = "https://api.github.com/repos/binarygeek119/decky-chrome/releases/latest"
    GITHUB_RELEASE_URL = "https://github.com/binarygeek119/decky-chrome/releases/latest"
    
    def __init__(self):
        self.browser_process = None
        self.current_url = "https://www.google.com"
        self.tab_order = 100  # Default tab order position
        self.settings_file = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")

    async def is_chrome_installed(self) -> bool:
        """Check if Google Chrome is installed via flatpak"""
        try:
            result = subprocess.run(
                ["flatpak", "list", "--app", "--columns=application"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return "com.google.Chrome" in result.stdout
        except Exception as e:
            decky.logger.error(f"Failed to check Chrome installation: {e}")
            return False

    async def install_chrome(self) -> bool:
        """Install Google Chrome via flatpak"""
        try:
            decky.logger.info("Installing Google Chrome via flatpak...")
            
            # Install Chrome system-wide (requires sudo on SteamOS)
            result = subprocess.run(
                ["flatpak", "install", "-y", "--system", "flathub", "com.google.Chrome"],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                decky.logger.info("Google Chrome installed successfully")
                return True
            else:
                decky.logger.error(f"Failed to install Chrome: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            decky.logger.error("Chrome installation timed out")
            return False
        except Exception as e:
            decky.logger.error(f"Failed to install Chrome: {e}")
            return False

    async def launch_browser(self, url: str) -> bool:
        """Launch Chromium browser with the specified URL"""
        try:
            self.current_url = url
            
            # Kill existing browser if running
            if self.browser_process:
                await self.close_browser()
            
            # Launch Chrome in the background
            # Using --start-fullscreen for better Gaming Mode experience
            # Chrome is installed as a flatpak on SteamOS
            self.browser_process = subprocess.Popen([
                "flatpak", "run", "com.google.Chrome",
                "--start-fullscreen",
                "--kiosk",
                "--incognito",
                url
            ])
            
            decky.logger.info(f"Launched browser with URL: {url}")
            return True
            
        except Exception as e:
            decky.logger.error(f"Failed to launch browser: {e}")
            return False

    async def get_current_url(self) -> str:
        """Get the current URL"""
        return self.current_url

    async def navigate_to(self, url: str) -> bool:
        """Navigate to a new URL by launching browser with new URL"""
        # For simplicity, we'll relaunch the browser with the new URL
        # A more sophisticated approach would use IPC with the browser process
        return await self.launch_browser(url)

    async def go_back(self) -> bool:
        """Go back in browser history"""
        # This would require IPC with the browser process
        # For now, return False to indicate not implemented
        decky.logger.warning("go_back not implemented - requires browser IPC")
        return False

    async def go_forward(self) -> bool:
        """Go forward in browser history"""
        decky.logger.warning("go_forward not implemented - requires browser IPC")
        return False

    async def reload(self) -> bool:
        """Reload the current page"""
        # Relaunch with current URL
        if self.browser_process:
            return await self.launch_browser(self.current_url)
        return False

    async def close_browser(self) -> bool:
        """Close the browser"""
        try:
            if self.browser_process:
                self.browser_process.terminate()
                self.browser_process.wait(timeout=5)
                self.browser_process = None
                decky.logger.info("Browser closed")
            return True
        except Exception as e:
            decky.logger.error(f"Failed to close browser: {e}")
            if self.browser_process:
                self.browser_process.kill()
                self.browser_process = None
            return False

    async def get_tab_order(self) -> int:
        """Get the current tab order position"""
        return self.tab_order

    async def set_tab_order(self, order: int) -> bool:
        """Set the tab order position and persist it"""
        try:
            self.tab_order = order
            # Persist to settings file
            import json
            with open(self.settings_file, 'w') as f:
                json.dump({'tab_order': self.tab_order}, f)
            decky.logger.info(f"Tab order set to: {order}")
            return True
        except Exception as e:
            decky.logger.error(f"Failed to set tab order: {e}")
            return False

    def _load_settings(self):
        """Load settings from file on startup"""
        try:
            import json
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    settings = json.load(f)
                    self.tab_order = settings.get('tab_order', 100)
                    decky.logger.info(f"Loaded tab order: {self.tab_order}")
        except Exception as e:
            decky.logger.error(f"Failed to load settings: {e}")

    async def get_current_version(self) -> str:
        """Get the current plugin version from package.json"""
        try:
            package_json_path = os.path.join(decky.DECKY_PLUGIN_DIR, "package.json")
            with open(package_json_path, 'r') as f:
                package_data = json.load(f)
                version = package_data.get('version', '0.0.0')
                return version
        except Exception as e:
            decky.logger.error(f"Failed to get current version: {e}")
            return "0.0.0"

    async def check_for_updates(self) -> dict:
        """Check GitHub for latest release"""
        try:
            decky.logger.info("Checking for updates...")
            
            # Fetch latest release info from GitHub API
            req = urllib.request.Request(
                self.GITHUB_API_URL,
                headers={'User-Agent': 'Decky-Chrome-Plugin'}
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                latest_version = data.get('tag_name', '').lstrip('v')
                current_version = await self.get_current_version()
                
                # Parse versions for comparison
                def parse_version(v):
                    try:
                        return tuple(map(int, v.split('.')))
                    except:
                        return (0, 0, 0)
                
                is_newer = parse_version(latest_version) > parse_version(current_version)
                
                # Find the download URL for the zip file
                download_url = None
                for asset in data.get('assets', []):
                    if asset.get('name', '').endswith('.zip'):
                        download_url = asset.get('browser_download_url')
                        break
                
                result = {
                    'has_update': is_newer,
                    'current_version': current_version,
                    'latest_version': latest_version,
                    'download_url': download_url,
                    'release_notes': data.get('body', ''),
                    'release_url': data.get('html_url', self.GITHUB_RELEASE_URL)
                }
                
                decky.logger.info(f"Update check complete: current={current_version}, latest={latest_version}, has_update={is_newer}")
                return result
                
        except urllib.error.HTTPError as e:
            decky.logger.error(f"HTTP error checking for updates: {e.code} - {e.reason}")
            return {'has_update': False, 'error': f'HTTP {e.code}'}
        except urllib.error.URLError as e:
            decky.logger.error(f"Network error checking for updates: {e.reason}")
            return {'has_update': False, 'error': f'Network error: {e.reason}'}
        except Exception as e:
            decky.logger.error(f"Error checking for updates: {e}")
            return {'has_update': False, 'error': str(e)}

    async def install_update(self, download_url: str) -> dict:
        """Download and install the update"""
        try:
            decky.logger.info(f"Downloading update from: {download_url}")
            
            # Create temporary directory for download
            with tempfile.TemporaryDirectory() as tmpdir:
                zip_path = os.path.join(tmpdir, "update.zip")
                
                # Download the zip file
                req = urllib.request.Request(
                    download_url,
                    headers={'User-Agent': 'Decky-Chrome-Plugin'}
                )
                
                with urllib.request.urlopen(req, timeout=120) as response:
                    with open(zip_path, 'wb') as f:
                        while True:
                            chunk = response.read(8192)
                            if not chunk:
                                break
                            f.write(chunk)
                
                decky.logger.info(f"Downloaded update to: {zip_path}")
                
                # Extract the zip file
                extract_dir = os.path.join(tmpdir, "extracted")
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                
                decky.logger.info(f"Extracted update to: {extract_dir}")
                
                # Find the plugin directory (should contain package.json)
                plugin_dir = None
                for root, dirs, files in os.walk(extract_dir):
                    if 'package.json' in files:
                        plugin_dir = root
                        break
                
                if not plugin_dir:
                    decky.logger.error("Could not find package.json in extracted files")
                    return {'success': False, 'error': 'Invalid update package'}
                
                decky.logger.info(f"Found plugin files in: {plugin_dir}")
                
                # Copy new files to plugin directory
                # Skip settings and data directories
                skip_dirs = {'settings', 'data', 'logs'}
                
                for item in os.listdir(plugin_dir):
                    src = os.path.join(plugin_dir, item)
                    dst = os.path.join(decky.DECKY_PLUGIN_DIR, item)
                    
                    # Skip directories that should not be overwritten
                    if os.path.isdir(src) and item in skip_dirs:
                        decky.logger.info(f"Skipping directory: {item}")
                        continue
                    
                    # Remove existing file/directory if it exists
                    if os.path.exists(dst):
                        if os.path.isdir(dst):
                            shutil.rmtree(dst)
                        else:
                            os.remove(dst)
                    
                    # Copy new file/directory
                    if os.path.isdir(src):
                        shutil.copytree(src, dst)
                    else:
                        shutil.copy2(src, dst)
                    
                    decky.logger.info(f"Updated: {item}")
                
                decky.logger.info("Update installed successfully. Restart required.")
                return {'success': True, 'message': 'Update installed. Please restart the plugin.'}
                
        except Exception as e:
            decky.logger.error(f"Error installing update: {e}")
            return {'success': False, 'error': str(e)}

    async def _main(self):
        """Called when plugin is loaded"""
        self._load_settings()
        decky.logger.info("Decky Chrome initialized")

    async def _unload(self):
        """Called when plugin is unloaded"""
        decky.logger.info("Decky Chrome unloading")
        await self.close_browser()

    async def _uninstall(self):
        """Called when plugin is uninstalled"""
        decky.logger.info("Decky Chrome uninstalled")
        await self.close_browser()

    async def _migration(self):
        """Migrate old data to new locations"""
        decky.logger.info("Migrating Decky Chrome data")
        decky.migrate_logs(
            os.path.join(decky.DECKY_USER_HOME, ".config", "decky-chrome", "chrome.log")
        )
        decky.migrate_settings(
            os.path.join(decky.DECKY_USER_HOME, ".config", "decky-chrome")
        )
