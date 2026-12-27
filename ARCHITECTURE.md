# Decky Chrome - CEF Integration Architecture

## Overview

This document describes the architecture of Decky Chrome, which now uses Steam's built-in Chromium Embedded Framework (CEF) instead of launching a separate Chrome process.

## Key Changes from v0.2.0

### Before (v0.2.0)
- Launched separate Chrome/Chromium process via flatpak
- Communicated with Chrome via subprocess management
- Limited integration with Steam UI
- Chrome had to be installed separately

### After (v0.3.0 - CEF Integration)
- Uses Steam's built-in Chromium Embedded Framework
- No separate browser process needed
- Direct integration with Steam's browser APIs
- Works out of the box on Steam Deck

## Architecture

### Core Components

#### 1. Steam CEF Access (`src/init.ts`)
```typescript
export const windowRouter = Router.WindowStore?.GamepadUIMainWindowInstance;
```
- Accesses Steam's internal browser management system
- Provides methods to create and manage browser views

#### 2. Tab Management (`src/classes/ChromeTabManager.ts`)
```typescript
const browser = windowRouter?.CreateBrowserView('DeckyChrome');
browser.LoadURL(url);
```
- Creates browser views for each tab
- Manages tab lifecycle (create, close, switch)
- Handles navigation (back, forward, reload)

#### 3. UI Component (`src/components/ChromeContent.tsx`)
- Displays tab bar with multiple tabs
- URL bar for navigation
- Navigation controls (back, forward, reload)
- Polls tab manager every 500ms for UI updates

#### 4. Backend (`main.py`)
- Simplified to handle only settings persistence
- No longer manages browser processes
- Settings stored in JSON format

## How It Works

### Tab Creation Flow

1. User clicks "+" button to create new tab
2. `ChromeTabManager.createTab()` is called
3. Steam's `windowRouter.CreateBrowserView()` creates a CEF instance
4. Browser loads the default or specified URL
5. Tab is added to the tabs array
6. UI updates to show the new tab

### Navigation Flow

1. User enters URL in the URL bar
2. User presses Enter or clicks "Go"
3. `ChromeTabManager.navigateTo(url)` is called
4. Active tab's browser view loads the new URL
5. Browser view updates automatically

### Tab Switching Flow

1. User clicks on a tab in the tab bar
2. `ChromeTabManager.setActiveTab(id)` is called
3. Active tab's browser view gets focus
4. UI updates to highlight the active tab

## Technical Implementation

### Browser View API

```typescript
// Create browser view
const browser = windowRouter.CreateBrowserView('DeckyChrome');

// Load URL
browser.LoadURL(url);

// Navigation
browser.m_browserView.GoBack();
browser.m_browserView.GoForward();

// Focus management
browser.m_browserView.SetFocus(true/false);

// Title changes
browser.m_browserView.on('set-title', (title) => { ... });

// Cleanup
browser.m_browserView.SetFocus(false);
browser.Destroy();
```

### State Management

The plugin uses React state to track:
- List of all tabs
- Active tab ID
- Current URL
- Tab titles (updated via event listeners)

## Limitations

1. **Browser View Display**: The browser view renders in Steam's compositor, not directly in the plugin UI. A placeholder is shown in the plugin panel.

2. **Full-Screen Mode**: To see the actual browser content, users need to use the "Open in Tab" feature which opens it in a dedicated Steam tab.

3. **Advanced Features**: Features like bookmarks, history, and gamepad navigation need additional implementation.

## Future Enhancements

1. **WebSocket Server**: Implement CDP (Chrome DevTools Protocol) communication like DeckWebBrowser for advanced control
2. **Gamepad Support**: Add Steam Deck button mappings for navigation
3. **Bookmarks**: Add bookmark management
4. **History**: Track browsing history
5. **Downloads**: Handle file downloads
6. **DevTools**: Integrate Chrome DevTools for debugging

## Credits

This architecture is based on [DeckWebBrowser](https://github.com/jessebofill/DeckWebBrowser) by jessebofill, which pioneered the use of Steam's CEF APIs for browser integration on Steam Deck.
