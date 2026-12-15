# Cardputer Zero Pocket Desktop

[简体中文](README.zh-CN.md) · [Build and install tools](CZTOOL.en.md) · [中文开发指南](CZTOOL.md)

A keyboard-first, Omarchy-inspired desktop for the M5Stack Cardputer Zero. It runs on Debian 13 ARM64 using labwc, Wayland and software rendering on the 320 × 170 display. This repository contains the adaptation source and examples. It does not include a flashable operating system, the vendor launcher, Grok binaries or network credentials.

![Pocket desktop](cardputer-zero.png) ![Help index](help-index-en.png)

## Help in English and Chinese

Press **Fn + H** or open **Help / Shortcuts** from **Alt + Space**. Press **L** on any page to switch between Chinese and English without losing your place. Help starts in Chinese and remembers the choice in `$XDG_CONFIG_HOME/cz-pocket/help-language`, defaulting to `~/.config/cz-pocket/help-language`. This preference affects the help overlay only.

| Key | Action |
| --- | --- |
| 1–9 or 0 | Jump to one of ten topics |
| Arrow keys, then Enter | Pick a topic in the index |
| A / D or Fn + L / M | Previous / next topic |
| Tab | Return to the index |
| Esc, Q or Fn + H | Close help |

![English scrolling guide](help-scroll-en.png) ![中文翻页帮助](help-scroll.png)

### Update a card that already has Help

Close the overlay. From the checkout on the card, run the following command and reopen Help. No session restart is needed.

```sh
sudo install -m 0644 pocket/help.py pocket/keys.txt /opt/cz-pocket/
```

For a standalone preview run `python3 -B pocket/help.py` in the card's Wayland session. It requires GTK 3, GtkLayerShell, PyGObject, Python Cairo bindings, Pango, Noto Sans CJK and DejaVu Sans Mono. On a new setup, merge the Help binding from [rc.xml](pocket/rc.xml) and the help entry from the [launcher](pocket/pocket).

## Everyday shortcuts

| Keys | Action |
| --- | --- |
| Alt + Space / Alt + Enter | Open the menu / local terminal |
| Alt + R / Alt + A | Resume remote Grok / open local Grok |
| Fn + L / Fn + M | Page up / down in a normal Grok prompt |
| Shift + Fn + L / M | Page up / down in a local terminal |
| Shift + Fn + K / N | Jump to the oldest / latest terminal output |
| Alt + V | Start or stop dictation for the remote Grok draft |
| Alt + I | Choose a project to build and install |
| Alt + N / Alt + G | Wi-Fi menu / WireGuard toggle |
| Alt + Shift + G | Toggle an existing 4G service |
| Alt + 1 / 2 / 3 | Change workspace |
| Alt + Esc | Switch between the pocket desktop and M5 launcher. Save first. |

The [keyboard guide](pocket/keys.txt) is also available as plain text. On this keyboard Fn + F / X and Fn + Z / C act as up / down and left / right.

## Remote agent and voice

Configure the card's SSH alias `home-ubuntu` with a dedicated key. Check the server fingerprint before connecting. The remote account needs tmux and Grok Build, and the tool collection belongs in `~/cz-kit`. Open **Alt + R**, scan the sign-in QR on a trusted device, and check the code before approving. **Ctrl + B**, then **D** detaches from the `cz-grok` session. **Agent Check** checks reachability and saved login status without calling the model.

![Voice help in English](help-voice-en.png) ![中文语音帮助](help-voice.png)

Dictation uses the left input of the ES8389. The [client](pocket/voice.py) sends up to 25 seconds of 16 kHz mono PCM through SSH to the [recognizer](voice/server.py). The audio is processed in memory. The transcript is pasted into the attached Grok pane. Review it before pressing Enter. Other clients attached to the same session can see the draft. **Voice test** previews text without pasting.

On the Ubuntu host the voice directory is `~/.local/share/cz-voice`. It contains `server.py`, a Python environment at `env/` with NumPy and sherpa-onnx 2.0.4, and `models/model.int8.onnx` plus `models/tokens.txt` from the [SenseVoice INT8 model](https://k2-fsa.github.io/sherpa/onnx/sense-voice/pretrained.html). The recognizer is configured for Mandarin. The help language does not change recognition.

## System integration

- [pocket](pocket/) contains the launcher, compositor and terminal settings, keyboard mappings and status overlays. The target installation uses `/opt/cz-pocket`. Device paths, seat rules and the vendor launcher need to match the target system.
- The optional [VPN](pocket/90-cz-wg0.example) and [4G](pocket/90-cz-4g.example) sudoers templates apply only to the named start and stop commands. Replace `CARD_USER` and validate with `visudo`. They expect separately configured `wg-quick@wg0.service` and `cardputer-4g.service`.
- [check-cardputer.sh](check-cardputer.sh) reports the board, display, input and desktop state. [boot/pocket-root](boot/pocket-root) is a reference initramfs hook for a specific dual-root layout. Review the hardware assumptions and back up the card before changing boot files.
- The [voice server](voice/), [examples](examples/), [packaging script](cztool.py) and [agent instructions](kit/AGENTS.md) are included. Generated packages, recordings, credentials, personal host details and disk images are excluded.
- The color scheme credits and upstream license are in [omarchy-license.txt](pocket/omarchy-license.txt).

## Tests

Use Python 3.10 or newer. The unit tests do not require the device, a model, or a GitHub account.

```sh
python3 -B -m unittest
python3 -B cztool.py build examples/remote-grok
```
