// The M5 launcher owns the LCD directly, outside labwc. Check the one
// return chord while it runs. Never grab, read or log a stream of events.
#include <fcntl.h>
#include <linux/input.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

enum state { WAIT_CLEAR, READY, PRESSED, RETURN };
static enum state transition(enum state state, bool alt, bool esc) {
    if (!alt && !esc) return state == PRESSED ? RETURN : READY;
    if (state == READY && alt && esc) return PRESSED;
    return state;
}

#ifdef TEST_CHORD
#include <assert.h>
int main(void) {
    assert(transition(WAIT_CLEAR, true, true) == WAIT_CLEAR);
    assert(transition(WAIT_CLEAR, false, false) == READY);
    assert(transition(READY, false, true) == READY);
    assert(transition(READY, true, false) == READY);
    assert(transition(READY, true, true) == PRESSED);
    assert(transition(PRESSED, true, false) == PRESSED);
    assert(transition(PRESSED, false, false) == RETURN);
    return 0;
}
#else
static bool pressed(const uint8_t *bits, unsigned code) {
    return (bits[code / 8] & (1U << (code % 8))) != 0;
}

int main(void) {
    pid_t launcher = getppid();
    enum state state = WAIT_CLEAR;
    int fd = -1;
    while (getppid() == launcher && launcher != 1) {
        if (fd < 0) {
            fd = open("/dev/input/cardputer-zero-internal", O_RDONLY | O_CLOEXEC);
            if (fd < 0) { sleep(1); continue; }
            state = WAIT_CLEAR;
        }
        uint8_t bits[16] = {0};
        if (ioctl(fd, EVIOCGKEY(sizeof bits), bits) < 0) {
            close(fd);
            fd = -1;
            sleep(1);
            continue;
        }
        bool alt = pressed(bits, KEY_LEFTALT) || pressed(bits, KEY_RIGHTALT);
        state = transition(state, alt, pressed(bits, KEY_ESC));
        if (state == RETURN) {
            execl("/usr/share/APPLaunch/bin/M5CardputerZero-Omarchy",
                  "M5CardputerZero-Omarchy", (char *)NULL);
            perror("M5 return");
            return 1;
        }
        usleep(30000);
    }
    return 0;
}
#endif
