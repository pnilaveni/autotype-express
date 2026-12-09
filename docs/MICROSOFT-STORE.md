# Microsoft Store submission

How to submit AutoType Express to the Microsoft Store, and the listing text to use. The package
itself is built by the release workflow (the `store-msix` artifact); see
[RELEASING.md](RELEASING.md#windows-microsoft-store-msix).

A Microsoft Store developer account for individuals is free:
https://storedeveloper.microsoft.com. Registration needs identity verification, which only the
account owner can do.

## One-time setup

1. Sign in to Partner Center (https://partner.microsoft.com/dashboard) with the developer account.
2. **Apps and games > New product > MSIX or PWA app**, and reserve the name
   **AutoType Express**.
3. Open **Product management > Product identity** and copy three values into the repository's
   **Settings > Secrets and variables > Actions > Variables**:

   | Partner Center field | Repository variable |
   | --- | --- |
   | Package/Identity/Name | `MSIX_IDENTITY_NAME` |
   | Package/Identity/Publisher (`CN=...`) | `MSIX_PUBLISHER` |
   | Package/Properties/PublisherDisplayName | `MSIX_PUBLISHER_DISPLAY_NAME` |

   These are not secrets. Without them the workflow builds the package with a placeholder
   identity that the Store rejects.

## Each release

1. After the release workflow finishes, open the run and download the `store-msix` artifact. It
   is an unsigned `.msix`; the Store signs it.
2. In Partner Center, **Start a new submission** (or **Update** for later versions).
3. **Packages:** upload the `.msix`. The version is the release version with a fourth part of
   `0` (for example `2.2.0.0`); each submission needs a higher version than the last.
4. Fill in the sections below, then **Submit for certification**. Certification usually takes up
   to a few business days.

## Submission answers

### Pricing and availability

- Price: **Free**. Markets: all. Visibility: public.

### Properties

- Category: **Productivity**. Subcategory: none.
- Privacy policy URL:
  https://github.com/pnilaveni/autotype-express/blob/main/PRIVACY.md
- Website: https://github.com/pnilaveni/autotype-express
- Support contact: https://github.com/pnilaveni/autotype-express/issues
- Product declarations: the app does **not** access, collect or transmit personal information.
  It has no in-app purchases or advertising.

### Restricted capability: `runFullTrust`

Partner Center asks why the package uses `runFullTrust`. Suggested answer:

> AutoType Express is a desktop (Win32) app packaged as MSIX. It needs full trust to send
> keystrokes to the window the user chooses with the Windows SendInput API, and to register its
> two global hotkeys (emergency stop and pause/resume) with RegisterHotKey. It does not use
> keyboard hooks, read other apps' input or access the network.

### Age ratings

Complete the IARC questionnaire. Truthful answers for this app: no violence, sexual content,
gambling, purchases, user-to-user communication, sharing of location or personal information,
or unrestricted internet access. The expected rating is suitable for all ages.

### Store listing (English)

**Description**

> AutoType Express types the text you give it into the window you choose: one real keystroke at
> a time, at the speed you set.
>
> Paste or write text, choose the speed, click Start typing, then click into the destination
> window. The text is entered there as if someone typed it on the keyboard.
>
> Useful for product demos and screen recordings, software and form testing, fields that block
> pasting, and remote desktops or virtual machines where the clipboard is not shared.
>
> Safe by default: typing pauses when you switch to another window, never goes into AutoType
> Express itself, and waits while you hold Ctrl, Alt or Win. An emergency-stop hotkey works
> from any window.
>
> Free and open source (GPL-3.0). No network access, no telemetry, no administrator rights.
>
> Please use it responsibly, and not where automated input is prohibited, such as online exams
> or games with anti-cheat rules.

**Short description:** Types any text into any app at the speed you choose.

**What's new in this version:** copy the release's section from `CHANGELOG.md`, in plain text.

**Product features** (up to 20, one per line):

- Types text as real keystrokes into any window
- Speed from 1 ms to 5 s per keystroke, shown as words per minute
- Optional natural speed variation, start delay and repeat count
- Start, pause, resume, stop and reset, with a progress bar
- Global emergency-stop and pause/resume hotkeys
- Pauses automatically when you switch windows
- Full Unicode: any script, accents, emoji and symbols, on any keyboard layout
- Line breaks become Enter and tabs become Tab
- Built-in and custom speed presets
- Light, dark and system themes
- No network access and no telemetry

**Keywords** (up to 7): auto type, typing automation, keystrokes, text expander, demo,
testing, typing speed

**Screenshots:** at least one; 1920 × 1080 or 1366 × 768 PNGs are suitable. Use the app's own
windows only, for example `docs/images/main-light.png`, `main-dark.png`, `typing-light.png` and
`paused-dark.png`. Do not show other companies' apps or logos.

**Store logos:** optional; the package already contains its icons. A 300 × 300 PNG from the
app logo can be added for the listing.

**Copyright:** © 2026 ClientsDemos. Portions © 2024–2026 AutoType Express contributors.
Licensed under GPL-3.0-or-later.

### Notes for certification

> No account or sign-in is needed. To test: start the app, click Dummy text, set the speed to
> 50 ms, click Start typing, then click into Notepad within the 5-second countdown. Press
> Ctrl+Alt+Esc to stop.

## After approval

- Install the app from the Store on a clean Windows PC, type into Notepad, and check that
  Settings > Apps lists it with the right publisher.
- The Store version is signed by Microsoft, so it shows no SmartScreen warning. The ZIP and EXE
  on the GitHub Releases page are signed separately (see [RELEASING.md](RELEASING.md)).
