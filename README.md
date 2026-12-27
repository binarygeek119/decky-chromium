# Decky Chrome

A web browser plugin for Decky Loader on Steam Deck with WebSocket-based CDP (Chrome DevTools Protocol) communication.

## Features

- **Multiple Tabs** - Open and manage multiple browser tabs
- **Navigation Controls** - Back, forward, reload buttons
- **URL Bar** - Enter URLs directly or use the Go button
- **WebSocket CDP** - Real-time communication with browser tabs
- **Tab State Management** - Persistent tab tracking and state

## Architecture

This plugin uses a WebSocket-based architecture to communicate with browser tabs:

1. **Python Backend** (`main.py`): Manages browser tabs and WebSocket server on port 8080
2. **Client Script** (`client.js`): Injected into browser tabs for CDP communication
3. **React Frontend** (`src/index.tsx`): UI for controlling the browser
4. **Settings** (`settings.py`): Persistent configuration storage

### How It Works

1. Backend starts a WebSocket server on `localhost:8080`
2. When a tab is created, the client script connects to the WebSocket
3. The client registers itself with the backend using a unique tab ID
4. CDP commands (navigate, reload, etc.) are sent over WebSocket
5. The client executes commands and reports state changes back

## Installation

Install via the Decky Loader plugin store, or manually:

1. Download the latest release from [GitHub Releases](https://github.com/binarygeek119/decky-chromium/releases)
2. Extract to `/home/deck/homebrew/plugins/decky-chrome/`
3. Restart Steam or Decky Loader

## Usage

1. Open the Quick Access menu (the `...` button)
2. Navigate to the Decky tab
3. Select "Decky Chrome"
4. Click "+" to create a new tab
5. Enter a URL and press Enter or click "Go"

## Development

### Prerequisites

- Node.js 20+
- pnpm 9+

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
│   └── index.tsx                    # React frontend
├── main.py                          # Python backend with WebSocket server
├── client.js                        # CDP client script for browser tabs
├── settings.py                      # Settings management
├── plugin.json                      # Plugin metadata
└── package.json                     # Node dependencies
```

## GitHub Actions

The plugin is automatically built and released via GitHub Actions:
- Every push triggers a build
- Tags with `v*` pattern create releases
- Release artifacts are available for download

## Requirements

- Decky Loader installed on Steam Deck
- Node.js 20+ (for building)
- pnpm 9+ (for building)

## Credits

WebSocket architecture inspired by [DeckWebBrowser](https://github.com/jessebofill/DeckWebBrowser).

## License

BSD-3-Clause

