# Decky Chrome - Steam CEF Integration Summary

## What Changed

Decky Chrome has been completely rewritten to use **Steam's built-in Chromium Embedded Framework (CEF)** instead of launching a separate Chrome process.

## Before vs After

### v0.2.0 (Old Architecture)
- ❌ Launched separate Chrome/Chromium process via flatpak
- ❌ Required Chrome to be installed on the system
- ❌ Communicated with Chrome via subprocess management
- ❌ Limited integration with Steam UI
- ❌ Complex process management code

### v0.3.0 (New Architecture)
- ✅ Uses Steam's built-in Chromium Embedded Framework
- ✅ No separate browser process needed
- ✅ No Chrome installation required
- ✅ Direct integration with Steam's browser APIs
- ✅ Simpler, more maintainable code

## How It Works

### Core Integration Point

```typescript
import { Router } from "decky-frontend-lib";

// Access Steam's internal browser management
const windowRouter = Router.WindowStore?.GamepadUIMainWindowInstance;

// Create a browser view
const browser = windowRouter.CreateBrowserView('DeckyChrome');
browser.LoadURL('https://www.google.com');
```

### Key Components

1. **`src/init.ts`** - Initializes access to Steam's browser APIs
2. **`src/classes/ChromeTabManager.ts`** - Manages browser tabs using Steam CEF
3. **`src/classes/SettingsManager.ts`** - Handles plugin settings
4. **`src/components/ChromeContent.tsx`** - Main UI with tabs and navigation
5. **`main.py`** - Simplified backend (settings only)

### Tab Management

```typescript
// Create tab
createTab(url: string) {
    const browser = windowRouter?.CreateBrowserView('DeckyChrome');
    browser.LoadURL(url);
    // ... tab management logic
}

// Navigation
goBack() { tab.browser.m_browserView.GoBack(); }
goForward() { tab.browser.m_browserView.GoForward(); }
reload() { tab.browser.LoadURL(tab.url); }
```

## Benefits

1. **No External Dependencies** - Works out of the box on Steam Deck
2. **Better Integration** - Uses Steam's native browser system
3. **Simpler Code** - No subprocess management needed
4. **More Stable** - No external process to crash or hang
5. **Faster** - No overhead of launching separate browser

## Current Limitations

1. **Browser View Display** - The browser view renders in Steam's compositor, so the plugin UI shows a placeholder. To see the actual browser, use the "Open in Tab" feature.

2. **Advanced Features** - Features like bookmarks, history, and full gamepad support need additional implementation.

## Next Steps

To fully integrate with Steam's CEF like DeckWebBrowser:

1. **WebSocket Server** - Implement CDP (Chrome DevTools Protocol) communication
2. **Script Injection** - Inject JavaScript into browser pages
3. **Gamepad Navigation** - Map Steam Deck buttons to browser actions
4. **Full-Screen Mode** - Better integration with Steam's display system

## References

- [DeckWebBrowser](https://github.com/jessebofill/DeckWebBrowser) - Original implementation by jessebofill
- [decky-frontend-lib](https://github.com/SteamDeckHomebrew/decky-frontend-lib) - Decky Loader frontend library
- Steam's CEF API documentation (internal to Steam)

## Files Changed

```
modified:   README.md
modified:   main.py
modified:   package.json
new file:   ARCHITECTURE.md
new file:   src/init.ts
new file:   src/classes/ChromeTabManager.ts
new file:   src/classes/SettingsManager.ts
new file:   src/components/ChromeContent.tsx
modified:   src/index.tsx
```

## Commit

```
feat: Rewrite to use Steam CEF integration

Major architecture change:
- Now uses Steam's built-in Chromium Embedded Framework (CEF)
- No longer launches separate Chrome process
- Uses Router.WindowStore.GamepadUIMainWindowInstance API
- Creates browser views via windowRouter.CreateBrowserView()
- Multiple tabs with proper state management
- Direct integration with Steam's browser system

Based on DeckWebBrowser architecture by jessebofill.
```
