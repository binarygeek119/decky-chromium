import { ServerAPI } from "decky-frontend-lib";

class SettingsManager {
    private settings: any = {
        defaultUrl: 'https://www.google.com',
        tabOrder: 100,
        autoInstall: false,
    };
    private serverApi?: ServerAPI;

    init(serverApi?: ServerAPI) {
        this.serverApi = serverApi;
        this.loadSettings();
    }

    private async loadSettings() {
        if (!this.serverApi) return;
        
        try {
            const result = await this.serverApi.callPluginMethod('get_settings', {});
            if (result.success && result.result) {
                this.settings = { ...this.settings, ...result.result };
            }
        } catch (e) {
            console.error('Failed to load settings:', e);
        }
    }

    async saveSetting(key: string, value: any) {
        this.settings[key] = value;
        if (this.serverApi) {
            try {
                await this.serverApi.callPluginMethod('save_setting', { key, value });
            } catch (e) {
                console.error('Failed to save setting:', e);
            }
        }
    }

    getSetting(key: string) {
        return this.settings[key];
    }
}

export const settingsManager = new SettingsManager();
