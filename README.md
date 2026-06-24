# System Hub

All-in-one Windows utility: system monitoring, app launcher, and a **smart context overlay** that adapts to what you're doing.

## Features

### Dashboard (Home)
- Live CPU, RAM, disk, GPU, and uptime
- Quick launch grid + run box

### Smart overlay
Detects your active app and switches layout automatically:
- **Music** (Spotify, etc.) — now playing, prev/play/next, system stats
- **Games** — CPU/RAM/GPU, quick actions (Task Manager, Explorer, Terminal)
- **Browser** — quick launch shortcuts
- **General** — network, battery, stats

Toggle: **Ctrl+Shift+O** or the **Toggle overlay** button  
Auto-appears when music or games are detected (configurable in Settings)

### All tabs
| Tab | Features |
|-----|----------|
| **Processes** | Top CPU/RAM processes, end task |
| **Network** | Live up/down speed, battery, total traffic |
| **Tools** | Clipboard history, weather, quick notes |
| **Schedule** | Launch apps at set times on chosen days |
| **Apps** | Add/remove apps with Browse button |
| **Settings** | Tray, startup, themes, overlay, alerts |

### Hotkeys
- **Ctrl+Shift+H** — show/hide main window
- **Ctrl+Shift+O** — toggle overlay

### Alerts
Tray notifications when CPU or RAM crosses your threshold (Settings tab).

## Quick start

Double-click **`run.bat`**.

## Add apps in-app

1. **Apps** tab → **Add app…**
2. Or **Home** → **+ Add**
3. Use **Browse…** to pick any `.exe`

## Overlay tips

- Drag the overlay by its header to reposition
- Set position in **Settings → Overlay position**
- Add games to `known_games` in `config.json` if auto-detect misses one

## Themes

Settings → Theme (blue, green, purple, orange, red, cyan). Restart for full apply.
