import { Router, getReactRoot } from "decky-frontend-lib";

export const pluginName = "Decky Chromium";
export const routePath = "/decky-chromium";
export const defaultUrl = "https://www.google.com";

export const windowRouter = Router.WindowStore?.GamepadUIMainWindowInstance;
export const SP_Window = (windowRouter as any)?.BrowserWindow;
export const getReactTree = () => getReactRoot(document.getElementById("root") as any);
