import { openUrl } from './utils';

export type ExternalBrowserTab = {
  id: string;
  title: string;
  url: string;
};

type Listener = () => void;

const tabs = new Map<string, ExternalBrowserTab>();
const listeners = new Set<Listener>();

function notify() {
  for (const l of [...listeners]) {
    try { l(); } catch {}
  }
}

export function registerExternalTab(tab: ExternalBrowserTab) {
  if (!tab?.id || !tab?.title || !tab?.url) {
    throw new Error('registerExternalTab requires {id,title,url}');
  }
  tabs.set(tab.id, { id: tab.id, title: tab.title, url: tab.url });
  notify();
  return () => unregisterExternalTab(tab.id);
}

export function unregisterExternalTab(id: string) {
  if (tabs.delete(id)) notify();
}

export function getExternalTabs(): ExternalBrowserTab[] {
  return [...tabs.values()];
}

export function subscribeExternalTabs(listener: Listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function openExternalUrl(url: string, newTab = false, autoKill = true) {
  openUrl(url, newTab, autoKill);
}

export function installExternalTabsApi() {
  const api = {
    registerTab: registerExternalTab,
    unregisterTab: unregisterExternalTab,
    getTabs: getExternalTabs,
    subscribe: subscribeExternalTabs,
    openUrl: (url: string, newTab = false, autoKill = true) => openExternalUrl(url, newTab, autoKill),
    openInBrowser: (url: string, autoKill = true) => openExternalUrl(url, true, autoKill),
  };
  (window as any).DeckyChromiumBrowser = api;
  (window as any).DeckyChromium = { ...(window as any).DeckyChromium, browser: api };
  window.dispatchEvent(new CustomEvent('decky-chromium-browser-ready', { detail: api }));
  return api;
}
