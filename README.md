# Decky Chrome

[![Build Decky Chrome Plugin](https://github.com/binarygeek119/decky-chrome/actions/workflows/build.yml/badge.svg)](https://github.com/binarygeek119/decky-chrome/actions/workflows/build.yml)

Embedded Google Chrome browser plugin for Decky Loader on Steam Deck.

## Features

- Launch Google Chrome directly from Gaming Mode
- URL navigation with history controls (back, forward, reload)
- Kiosk mode for full-screen browsing experience
- Incognito mode by default for privacy

## Installation

### Option 1: Download from Releases (Recommended)

1. Go to the [Releases page](https://github.com/binarygeek119/decky-chrome/releases)
2. Download the latest `decky-chrome-v*.zip`
3. Extract to `/home/deck/homebrew/plugins/`
4. Restart Steam or Decky Loader

### Option 2: Build from Source

1. Install [Decky Loader](https://decky.xyz/) on your Steam Deck
2. Build this plugin (see Development section)
3. Copy the built plugin to `/home/deck/homebrew/plugins/decky-chrome/`
4. Restart Steam or Decky Loader

## Development

### Prerequisites

- Node.js v16.14+
- pnpm v9
- Docker (for backend builds, optional)

### Setup

```bash
# Install dependencies
pnpm install

# Build the plugin
pnpm run build

# Watch mode (auto-rebuild on changes)
pnpm run watch
```

### Continuous Integration

GitHub Actions automatically builds the plugin on every push:
- **Push/PR**: Builds and uploads artifacts (downloadable from Actions tab)
- **Tags (v*)**: Creates a GitHub Release with a downloadable zip

To create a release:
```bash
git tag v0.1.0
git push origin v0.1.0
```

### Project Structure

```
deckychromium/
├── src/
│   └── index.tsx       # React frontend (UI panel)
├── main.py             # Python backend (browser management)
├── plugin.json         # Plugin metadata
├── package.json        # Node dependencies
├── rollup.config.js    # Build configuration
└── tsconfig.json       # TypeScript configuration
```

## Usage

1. Press the `...` (Quick Access) button on your Steam Deck
2. Navigate to the Decky Loader tab
3. Select "Decky Chrome"
4. Enter a URL and press Enter or click "Launch Browser"
5. Use navigation buttons to control the browser

## How It Works

The plugin has two parts:

- **Frontend (React)**: UI panel in the Quick Access Menu for URL input and controls
- **Backend (Python)**: Manages the Google Chrome browser process, launching it in kiosk mode

## Limitations

- Navigation history (back/forward) requires browser IPC which is not yet implemented
- Browser runs as a separate process, not embedded in the Steam UI
- Requires Google Chrome to be installed on the system (available as flatpak: `com.google.Chrome`)

## Future Enhancements

- Embedded browser view (WebView component)
- Bookmarks management
- Download manager
- Browser IPC for full navigation control
- Tabs support
- Custom user agent and settings

## License

BSD-3-Clause

## Credits

Built with [Decky Plugin Template](https://github.com/SteamDeckHomebrew/decky-plugin-template)
