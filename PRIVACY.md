# Privacy policy

AutoType Express does not collect, send or share any personal data.

This policy covers the AutoType Express application on Windows, macOS and Linux, including the
Microsoft Store version, as published from https://github.com/pnilaveni/autotype-express.

## What the app does with your text

- The text you enter is used only to type it into the window you choose, on your own computer.
- The app does not read what you type on your keyboard. It has no keyboard hooks. It only
  listens for its own global hotkeys (emergency stop and pause/resume).
- Your text is saved only if you turn on **Remember text between sessions**, which is off by
  default. It is then stored unencrypted in the settings file on your computer, as the setting
  explains.

## Data stored on your computer

- **Settings** (speed, delays, presets, theme, hotkeys, window size) are saved in a settings file
  in your user profile:
  - Windows: `%APPDATA%\AutoType Express\settings.json`
  - macOS: `~/Library/Application Support/AutoType Express/settings.json`
  - Linux: `~/.config/autotype-express/settings.json`
- **A log file** in a `logs` folder next to the settings records when the app starts and exits,
  and any errors. It never contains the text you type or the titles of other windows. It is
  limited to about 512 KB, plus one previous copy.

You can delete these files at any time. Windows normally removes them when you uninstall the
Microsoft Store version, because it keeps a Store app's files separate.

## Network access

The app makes no network connections. It has no telemetry, analytics, crash reporting,
advertising or update checks, and it contains no third-party tracking code.

## Permissions

- **macOS:** the Accessibility permission, which macOS requires for any app that types into
  other apps.
- **Windows (Microsoft Store version):** the `runFullTrust` capability, which lets a desktop app
  send keystrokes to other windows.
- **Linux:** none beyond a normal X11 session.

## Children

The app does not knowingly collect data from anyone, including children.

## Changes and contact

Changes to this policy are published in this file, with the repository's history. Questions:
open an issue at https://github.com/pnilaveni/autotype-express/issues. Report security problems
privately as described in [SECURITY.md](SECURITY.md).

Last updated: 2026-12-09
