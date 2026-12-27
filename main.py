import os
import subprocess
import asyncio
import shutil
import decky

class Plugin:
    def __init__(self):
        self.browser_process = None
        self.current_url = "https://www.google.com"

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

    async def _main(self):
        """Called when plugin is loaded"""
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
