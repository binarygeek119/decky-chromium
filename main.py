import os
import json
import decky

class Plugin:
    def __init__(self):
        self.settings_file = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")
        self.settings = {
            "default_url": "https://www.google.com",
            "tab_order": 100,
            "auto_install": False,
        }
        self._load_settings()

    def _load_settings(self):
        """Load settings from file"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    loaded = json.load(f)
                    self.settings.update(loaded)
                decky.logger.info("Settings loaded successfully")
        except Exception as e:
            decky.logger.error(f"Failed to load settings: {e}")

    def _save_settings(self):
        """Save settings to file"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f)
        except Exception as e:
            decky.logger.error(f"Failed to save settings: {e}")

    async def get_settings(self) -> dict:
        """Get all settings"""
        return self.settings

    async def save_setting(self, key: str, value: any) -> bool:
        """Save a single setting"""
        try:
            self.settings[key] = value
            self._save_settings()
            decky.logger.info(f"Setting saved: {key} = {value}")
            return True
        except Exception as e:
            decky.logger.error(f"Failed to save setting: {e}")
            return False

    async def _main(self):
        """Called when plugin is loaded"""
        decky.logger.info("Decky Chrome initialized (CEF integration)")

    async def _unload(self):
        """Called when plugin is unloaded"""
        decky.logger.info("Decky Chrome unloading")

    async def _uninstall(self):
        """Called when plugin is uninstalled"""
        decky.logger.info("Decky Chrome uninstalled")

    async def _migration(self):
        """Migrate old data to new locations"""
        decky.logger.info("Migrating Decky Chrome data")
