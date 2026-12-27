import { ServerAPI } from "decky-frontend-lib"
import { v4 as uuidv4 } from "uuid"
class BackendService {
    serverApi: ServerAPI | null
    constructor() {
        this.serverApi = null
    }

    init(serverApi: ServerAPI) {
        this.serverApi = serverApi
    }

    runInTarget(id: string, fn: Function, async: boolean = false, ...args: any[]) {
        let strArgs: string[]
        if (args) {
            strArgs = args.map((arg) => {
                return JSON.stringify(arg)
            })
        }
        const code = '(' + fn.toString() + ')' + `(${strArgs! ? strArgs.join(',') : ''})`
        return this.serverApi!.callPluginMethod('execute_in_target', { code, frontendId: id, run_async: async })
    }

    async setMainTab() {
        const id = uuidv4();
        const res = await this.serverApi!.callPluginMethod<{ frontend_id: string }, { key: string, port: number }>('set_main_tab', { frontend_id: id });
        if (!res.success) throw new Error(res.result);
        return { id, ...res.result };
    }

    async widevineStatus() {
        return this.serverApi!.callPluginMethod('widevine_status');
    }

    async installWidevine() {
        return this.serverApi!.callPluginMethod('install_widevine');
    }

    async checkUpdate() {
        return this.serverApi!.callPluginMethod('check_update');
    }

    async doUpdate() {
        return this.serverApi!.callPluginMethod('do_update');
    }

    async getSpeedDial() {
        return this.serverApi!.callPluginMethod('get_speed_dial');
    }

    async addSpeedDial(url: string, title: string = "") {
        return this.serverApi!.callPluginMethod('add_speed_dial', { url, title });
    }

    async getSpeedDialUrl() {
        return this.serverApi!.callPluginMethod('get_speed_dial_url');
    }
}

export const backendService = new BackendService()