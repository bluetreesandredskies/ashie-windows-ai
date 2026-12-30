# Changelog

## 2.0

### Terminal and git
- Troubleshooting and git in any folder, one command at a time, each only after your yes.

### OpenCode
- "Open OpenCode in <folder> and ask it to <task> using <model>": backup, confirm, run, verify, report.

### First run
- A guided Groq key step (ask later or stay offline forever) and a short tutorial.
- Expressive online voice (Orpheus) when a key is set.

### Voice
- New natural offline voice (Kokoro). Run `python ashie.py --setup-voice` once. `"tts_engine": "offline"` skips online voices.

### Screen mode (new, off by default)
- `"screen_vision": true`: she looks at a screenshot before each step, then points, clicks, drags, types and scrolls.
- "point to ...", "what should I do next", "on screen ...". Move the mouse to stop her.

### Fixed
- Volume and mute helpers crashed with current `pycaw` (`AudioDevice` has no `Activate`).
- "mute" / "unmute" both toggled, so "unmute" could mute.
- Volume and brightness commands were handled twice; the key-press version shadowed the precise one.
- Number words ("five", "forty five") now work in timers and reminders; "90 seconds" as a timer follow-up is no longer 90 minutes.
- "tonight at 8" and "today at 6" no longer create reminders in the past.
- "at 6 tomorrow", "tonight at 8" and "friday at 5pm" keep both the day and the time.
- `active_seconds` was documented but did nothing.

### Added
- Optional follow-up window (`active_seconds`, off by default) and "stop listening".
- "half past six", "quarter to nine", "an hour and a half".
