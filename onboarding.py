"""First-run guide: optional Groq key, then a short tutorial. All typed in the console."""
import json, urllib.error, urllib.request
from pathlib import Path

GUIDE = """
Ashie can use a free Groq key for a smarter brain, a more expressive voice and screen mode.
It is the only key she needs. To get one:
  1. Open https://console.groq.com/keys
  2. Sign up or log in
  3. Click "Create API Key", name it Ashie, and copy it (it starts with gsk_)
  4. Paste it below (in most consoles, right-click pastes)
For the expressive voice, also open
https://console.groq.com/playground?model=canopylabs/orpheus-v1-english and accept the model's terms once.
"""

TUTORIAL = [
    ("Talking to her", 'Start with her name: "Ashie, what time is it". Say "bye" to close her.'),
    ("Reminders and lists", '"Remind me to stretch in forty five minutes", "add task buy milk", "take a note ...".'),
    ("Your PC", '"Open Notepad", "volume 40", "brightness 70", "take a screenshot".'),
    ("Screen mode", 'Off until you set "screen_vision": true. Then "point to ...", "what should I do next".\n'
                    "It sends screenshots to Groq. Move the mouse to stop her."),
    ("Dashboard", 'Say "open dashboard" to see reminders, tasks, notes and memory.'),
    ("Later on", "python ashie.py --setup changes your key choice. --tutorial shows this again."),
]


def load(folder):
    try:
        return json.loads((Path(folder) / "onboarding.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def save(folder, state):
    (Path(folder) / "onboarding.json").write_text(json.dumps(state), encoding="utf-8")


def check_key(key):
    """True = works, False = rejected, None = couldn't reach Groq."""
    req = urllib.request.Request("https://api.groq.com/openai/v1/models",
                                 headers={"Authorization": "Bearer " + key, "User-Agent": "Ashie/2.0"})
    try:
        urllib.request.urlopen(req, timeout=10).close()
        return True
    except urllib.error.HTTPError as e:
        return False if e.code == 401 else None
    except Exception:
        return None


def tutorial(ask=input, show=print):
    for i, (title, text) in enumerate(TUTORIAL, 1):
        show(f"\n[{i}/{len(TUTORIAL)}] {title}\n{text}")
        if ask("Enter for next, q to skip: ").strip().lower() == "q":
            break


def run(folder, has_key, save_key, force=False, ask=input, show=print, check=check_key):
    """Returns the chosen mode: 'online', 'later' or 'offline'."""
    state = load(folder)
    mode = state.get("mode")
    if has_key and not force:
        mode = "offline" if mode == "offline" else "online"
    elif force or mode in (None, "later", "online"):
        show(GUIDE)
        mode = None
        while mode is None:
            key = ask("Paste your key, or press Enter if you'd rather not: ").strip().strip('"\'')
            if key.lower() in ("", "no", "n", "skip"):
                show("Okay, no problem.\n  1 = I'll add a key later (I'll ask again next time)\n"
                     "  2 = Stay offline forever (I won't ask again)")
                choice = ""
                while choice not in ("1", "2"):
                    choice = ask("1 or 2: ").strip()
                mode = "later" if choice == "1" else "offline"
            elif not key.startswith("gsk_") or check(key) is False:
                show("That key didn't work. Check that you copied all of it.")
            else:
                save_key(key)
                show("Key saved.")
                mode = "online"
    state["mode"] = mode
    save(folder, state)
    if not state.get("tutorial_done"):
        if ask("\nWant a quick tour of what I can do? (y/n): ").strip().lower().startswith("y"):
            tutorial(ask, show)
        state["tutorial_done"] = True
        save(folder, state)
    return mode
