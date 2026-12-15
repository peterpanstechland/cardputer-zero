#!/bin/sh
# Run with sh over ADB or SSH. Only inspect the running system.
export LC_ALL=C

if [ ! -r /proc/device-tree/model ]; then
    echo "No device tree found. Run this on the Cardputer Zero." >&2
    exit 1
fi

printf 'Board: '
tr -d '\000' < /proc/device-tree/model
printf '\nKernel: '
uname -rm
grep -E '^(PRETTY_NAME|VERSION_CODENAME)=' /etc/os-release
grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
df -h /

printf '\nDisplay and input\n'
for fb in /sys/class/graphics/fb[0-9]*; do
    [ -r "$fb/name" ] || continue
    printf '%s: %s %s\n' "$fb" "$(cat "$fb/name")" "$(cat "$fb/virtual_size")"
done
for connector in /sys/class/drm/card*-*; do
    [ -r "$connector/status" ] || continue
    printf '%s: %s ' "$connector" "$(cat "$connector/status")"
    head -n 3 "$connector/modes" | tr '\n' ' '
    printf '\n'
done
ls -l /dev/fb* /dev/dri/card* /dev/dri/render* /run/user/*/wayland-[0-9] 2>/dev/null
if command -v fuser >/dev/null && [ -e /dev/fb_lcd ]; then
    fuser -v /dev/fb_lcd 2>&1
fi
grep -iE 'keyboard|tca8418|cardputer|keypad' /sys/class/input/event*/device/name 2>/dev/null
grep -Ei '^(dtoverlay=(cardputer|vc4|m5stack)|gpu_mem=|arm_64bit=)' /boot/firmware/config.txt 2>/dev/null

printf '\nDesktop and terminal\n'
ps -eo uid,comm | grep -Ei 'labwc|M5Cardputer|APPLaunch|Xorg|Xwayland|sway|Hyprland'
for tool in foot tmux fuzzel eglinfo labwc sway; do
    command -v "$tool" || printf '%s unavailable\n' "$tool"
done
if command -v eglinfo >/dev/null && command -v timeout >/dev/null; then
    MESA_SHADER_CACHE_DISABLE=true timeout 10 eglinfo -B 2>/dev/null |
        grep -Ei 'platform:|EGL driver name|OpenGL ES profile (renderer|version)' |
        head -n 32
fi
