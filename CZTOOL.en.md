# Build a Cardputer Zero tool

[简体中文](CZTOOL.md) · [Project overview](README.md)

The Ubuntu host builds packages. The card pulls them over SSH, so the host needs no USB connection. The desktop and the package launcher must already be installed on the card.

## Set up the host

Use Python 3.10 or newer. From a checkout on Ubuntu, create a fresh build directory. If you already have a kit, review and merge updates instead of replacing your projects.

```sh
mkdir -m 700 ~/cz-kit
cp cztool.py test_cztool.py CZTOOL.md CZTOOL.en.md ~/cz-kit/
cp kit/AGENTS.md ~/cz-kit/
cp -R examples ~/cz-kit/
cd ~/cz-kit
ln -s examples/agent-check agent-check
ln -s examples/card-status card-status
ln -s examples/remote-grok remote-grok
python3 -B -m unittest
python3 cztool.py projects
```

The card expects the SSH alias `home-ubuntu`. Configure it for the intended user and host, verify the host fingerprint, and test `ssh home-ubuntu` before using the shortcuts. On the card, [cz-get](pocket/cz-get) belongs at `/usr/local/bin/cz-get` and must be executable. Remote Grok also requires tmux and Grok Build on Ubuntu and the Remote Grok client on the card. You can build projects without Grok.

## Make a tool

```sh
cd ~/cz-kit
python3 cztool.py new tea-timer
# Edit tea-timer/main.py, then test it.
python3 tea-timer/main.py
python3 cztool.py build tea-timer
python3 cztool.py projects
```

Keep the project directory and the manifest ID identical. Bump the version before shipping an update. The builder writes a Debian package and reports its SHA-256 digest.

```json
{
  "id": "tea-timer",
  "name": "Tea Timer",
  "version": "1.0.0",
  "entry": "main.py",
  "files": [],
  "depends": [],
  "gui": false
}
```

- Use a short ID beginning with a lowercase letter. The remaining characters can be lowercase letters, digits or hyphens.
- Only the entry point and files explicitly listed in the manifest are included. Keep credentials and personal data out of the package.
- Python and shell entry points run with the system Python 3 or `/bin/sh`. Native entry points must be Linux ARM64 ELF files. Build any native dependencies for the target too.
- A terminal app runs in a small fullscreen window and waits for Enter after exit. Set `gui` to true for a Wayland app. Design for 320 × 170 and keyboard input.
- Use the home directory for application settings and data. The installed working directory is `/opt/cz-apps/<id>/app`.

## Install and update

On the **card**, press **Alt + I** or run `cz-get tea-timer`. The client requests a build, fetches the package, checks its hash and metadata, and asks for confirmation. Review the source and trust the build host before installing. Missing Debian dependencies must be installed separately. The card may ask for a sudo password. Use **Alt + Space** to launch the tool.

Repeat the same steps to update. To remove the package, run `sudo dpkg --remove cz-tool-tea-timer` on the card. Removing the package leaves user data in place.

## Push from another computer

These alternatives require separate access from the development computer to the card. Replace the sample SSH target with your own.

```sh
python3 cztool.py --ssh carduser@cardputer.local list
python3 cztool.py --ssh carduser@cardputer.local install tea-timer
python3 cztool.py --ssh carduser@cardputer.local remove tea-timer
```

On a computer with USB access and the adapted system's root ADB service, use `python cztool.py install tea-timer`. The script checks for the Cardputer Zero and its adapted launcher. Use `--serial` to select the intended card when more than one is connected.
