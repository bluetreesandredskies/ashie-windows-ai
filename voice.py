"""Natural offline voice (Kokoro-82M). Setup once: python ashie.py --setup-voice"""
import json, os, re, tempfile, urllib.request, wave
from pathlib import Path

URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
_model = None


def ready(folder):
    return all((Path(folder) / f).exists() for f in FILES)


def setup(folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = Path(folder) / name
        if dest.exists():
            continue
        print(f"Downloading {name} (one time, the model is about 310 MB)...")
        part = dest.with_suffix(dest.suffix + ".part")      # a broken download never looks complete
        urllib.request.urlretrieve(URL + name, part)
        os.replace(part, dest)
    print("Offline voice ready.")


def speak(text, folder, play, name="af_heart", speed=1.05):
    """Speaks sentence by sentence so she starts sooner. False = nothing was said, use another voice."""
    global _model
    if not ready(folder):
        return False
    said = False
    try:
        import numpy as np
        from kokoro_onnx import Kokoro
        if _model is None:
            _model = Kokoro(str(Path(folder) / FILES[0]), str(Path(folder) / FILES[1]))
        for part in filter(None, re.split(r"(?<=[.!?])\s+", text.strip())):
            samples, rate = _model.create(part, voice=name, speed=float(speed), lang="en-us")
            fd, path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            try:
                with wave.open(path, "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
                    w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
                if not play(path):
                    return said
                said = True
            finally:
                os.remove(path)
        return said
    except Exception as e:
        print("(offline neural voice unavailable)", e)
        return said


def mood(text):
    """One-word Orpheus vocal direction for a reply."""
    if re.search(r"\b(sorry|couldn't|can't|sad|failed|problem)\b", text, re.I):
        return "gentle"
    if re.search(r"\b(haha|funny|joke)\b", text, re.I):
        return "playful"
    return "excited" if "!" in text else "cheerful"


def chunks(text, size=185):
    """Orpheus takes at most 200 characters per request, including the direction."""
    out = []
    for word in text.split():
        word = word[:size]
        if out and len(out[-1]) + len(word) < size and not out[-1].endswith((".", "!", "?")):
            out[-1] += " " + word
        else:
            out.append(word)
    return out


def expressive(text, key, name, play):
    """Groq Orpheus. Raises if nothing could be said, so the caller can fall back."""
    said = False
    for part in chunks(text):
        body = {"model": "canopylabs/orpheus-v1-english", "voice": name, "response_format": "wav",
                "input": f"[{mood(text)}] {part}"}
        req = urllib.request.Request("https://api.groq.com/openai/v1/audio/speech", json.dumps(body).encode(),
                                     {"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                      "User-Agent": "Ashie/2.0"})
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            with urllib.request.urlopen(req, timeout=15) as r, open(path, "wb") as f:
                f.write(r.read())
            said = play(path) or said
        except Exception:
            if not said:
                raise
            break
        finally:
            os.remove(path)
    return said
