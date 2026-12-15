"""One-shot recognizer for the card. PCM and drafts arrive only on stdin."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess as sp
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
RATE = 16000
LIMIT = 25
SESSION = "cz-grok"


def clean(text):
    value = " ".join(text.split())
    return "".join(c for c in value if not unicodedata.category(c).startswith("C")).strip()


def recognize(pcm):
    if not 9600 <= len(pcm) <= 2 * RATE * LIMIT or len(pcm) % 2:
        return {"state": "short"}
    import numpy as np
    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32)
    samples -= samples.mean()
    # Remove very quiet margins, keeping enough context for initial consonants.
    frame = 640
    frames = samples[:len(samples)//frame*frame].reshape(-1, frame)
    levels = np.sqrt(np.mean(frames**2, axis=1))
    active = np.flatnonzero(levels >= 80)
    if len(active) < 4:
        return {"state": "quiet"}
    samples = samples[max(0, (active[0]-6)*frame):(active[-1]+9)*frame]
    samples = np.clip(samples * min(12., 25000./max(1., np.percentile(np.abs(samples),99.98))),
                      -32767, 32767).astype(np.float32) / 32768
    import sherpa_onnx
    folder = ROOT / "models"
    recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(folder / "model.int8.onnx"), tokens=str(folder / "tokens.txt"),
        language="zh", use_itn=True, num_threads=3, provider="cpu")
    stream = recognizer.create_stream()
    stream.accept_waveform(RATE, samples)
    recognizer.decode_stream(stream)
    text = clean(re.sub(r"<\|[^|]*\|>", "", stream.result.text))
    if not text or not any(c.isalnum() for c in text):
        return {"state": "quiet"}
    if len(text) > 800:
        return {"state": "long"}
    return {"state": "ok", "text": text}


def tmux(*args, data=None):
    return sp.run(["tmux", *args], input=data, stdout=sp.PIPE, stderr=sp.DEVNULL,
                  timeout=4, check=True).stdout.decode().strip()


def target():
    fmt = "#{session_name} #{session_attached} #{pane_id} #{pane_current_command} #{pane_in_mode} #{pane_input_off}"
    try:
        info = tmux("list-panes", "-t", SESSION, "-F", fmt)
    except sp.CalledProcessError:
        return None
    match = re.fullmatch(re.escape(SESSION) + r" [1-9]\d* (%\d+) grok 0 0", info)
    return match and match[1]


def draft(text):
    # Never press Enter. No text goes into a shell command or the command line.
    if not text or text != clean(text) or len(text) > 800 or text.startswith(("/", "!")):
        return {"state": "unsafe"}
    pane = target()
    if not pane:
        return {"state": "no-grok"}
    buf = "cz-voice-" + secrets.token_hex(8)
    try:
        tmux("load-buffer", "-b", buf, "-", data=text.encode())
        if target() != pane:
            return {"state": "no-grok"}
        tmux("paste-buffer", "-p", "-d", "-b", buf, "-t", pane)
    finally:
        try:
            tmux("delete-buffer", "-b", buf)
        except sp.CalledProcessError:
            pass
    return {"state":"pasted"}


def main():
    import resource

    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    op = sys.argv[1:]
    try:
        if op == ["listen"]:
            result = recognize(sys.stdin.buffer.read(2*RATE*LIMIT+1))
        elif op == ["draft"]:
            result = draft(sys.stdin.buffer.read(4096).decode())
        else:
            result = {"state": "error"}
    except Exception:
        result = {"state": "error"}
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
