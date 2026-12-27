# Decky Chrome

A web browser plugin for Decky Loader on Steam Deck that uses Steam's built-in Chromium Embedded Framework (CEF).

## Features

- **Multiple Tabs** - Open and manage multiple browser tabs
- **Navigation Controls** - Back, forward, reload buttons
- **URL Bar** - Enter URLs directly or use the Go button
- **Steam CEF Integration** - Uses Steam's built-in browser engine (no separate Chrome process needed)
- **Gamepad Support** - Navigate using Steam Deck controls

## Architecture

This plugin integrates with Steam's Chromium Embedded Framework (CEF) using the same approach as [DeckWebBrowser](https://github.com/jessebofill/DeckWebBrowser):

- Uses `Router.WindowStore.GamepadUIMainWindowInstance` to access Steam's browser APIs
- Creates browser views via `windowRouter.CreateBrowserView()`
- Manages multiple tabs with proper state management
- No external browser process required

## Installation

Install via the Decky Loader plugin store, or manually:

1. Download the latest release from [GitHub Releases](https://github.com/binarygeek119/decky-chrome/releases)
2. Extract to `/home/deck/homebrew/plugins/decky-chrome/`
3. Restart Steam or Decky Loader

## Usage

1. Open the Quick Access menu (the `...` button)
2. Navigate to the Decky tab
3. Select "Decky Chrome"
4. Use the tab bar to manage multiple tabs
5. Enter URLs in the URL bar and press Enter or click "Go"

## Development

### Prerequisites

- Node.js v16.14+
- pnpm v9

### Building

```bash
# Install dependencies
pnpm install

# Build the plugin
pnpm run build

# Watch mode (auto-rebuild on changes)
pnpm run watch
```

### Project Structure

```
deckychromium/
├── src/
│   ├── index.tsx                    # Main plugin entry point
│   ├── init.ts                      # Steam CEF initialization
│   ├── classes/
│   │   ├── ChromeTabManager.ts      # Tab management using Steam CEF
│   │   └── SettingsManager.ts       # Settings persistence
│   └── components/
│       └── ChromeContent.tsx        # Main UI component
├── main.py                          # Python backend (settings only)
├── plugin.json                      # Plugin metadata
└── package.json                     # Node dependencies
```

## Technical Details

### How It Works

1. **Steam CEF Access**: The plugin accesses Steam's internal browser APIs through `Router.WindowStore?.GamepadUIMainWindowInstance`

2. **Browser Views**: Each tab creates a browser view using `windowRouter.CreateBrowserView('DeckyChrome')`

3. **Tab Management**: The `ChromeTabManager` class handles creating, closing, and switching between tabs

4. **UI Updates**: The React component polls the tab manager every 500ms to update the UI with current tab state

### Limitations

- The browser view renders within Steam's compositor, so you'll see a placeholder in the plugin UI
- Full CEF integration requires additional work to properly display the browser view in the Steam UI
- Some advanced features (gamepad navigation, bookmarks, etc.) need to be implemented

## Credits

Based on the architecture of [DeckWebBrowser](https://github.com/jessebofill/DeckWebBrowser) by jessebofill.

## License

BSD-3-Clause
