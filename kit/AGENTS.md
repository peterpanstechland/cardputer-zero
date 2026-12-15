# Cardputer Zero tools

This is the Ubuntu build directory for a Debian ARM64 Cardputer Zero. Develop here. The card pulls packages over SSH. When the user asks for a new card app, use this workflow.

- Pick a short lowercase ID with letters, digits and hyphens, starting with a letter. Run `python3 cztool.py new my-tool` with that ID if it is new. Edit only the intended project. Keep the directory name and app.json id identical.
- Prefer a Python 3 standard-library terminal app for the 320 × 170 screen, around 44 columns and 10 lines. The launcher waits for Enter after it exits. Keep RAM use low. For a GUI use the Wayland session with gui set to true. For native binaries target ARM64 Linux, even though this host is x86-64.
- Include only necessary files in app.json. Use relative paths for assets. Keep keys, tokens, personal data and local settings outside the package. Store user changes in the user's home directory. List any extra Debian dependencies. Bump the version when updating.
- Test the application safely and build it with `python3 cztool.py build my-tool` from this directory. Check `python3 cztool.py projects`. Report the project ID, version, tests, dependencies and what remains to verify on the card.
- The user installs on the card using Alt+I, or `cz-get my-tool` in the card terminal. Leave install confirmation to the user. Do not request credentials, use sudo, change the deploy tools or push to the device as part of a normal app build.
- Reply briefly in the user's language for the small screen. See CZTOOL.md for app.json examples.
