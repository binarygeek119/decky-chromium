import os
import json
import decky

class SettingsManager:
    def __init__(self):
        self.settings_file = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")
        self.settings = {}
        self.load()
    
    def load(self):
        """Load settings from file"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    self.settings = json.load(f)
        except Exception as e:
            decky.logger.error(f"Failed to load settings: {e}")
            self.settings = {}
    
    def save(self):
        """Save settings to file"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            decky.logger.error(f"Failed to save settings: {e}")
    
    async def get(self, key: str, default=None):
        """Get a setting value"""
        return self.settings.get(key, default)
    
    async def set(self, key: str, value):
        """Set a setting value"""
        self.settings[key] = value
        self.save()
    
    async def get_all(self):
        """Get all settings"""
        return self.settings.copy()
