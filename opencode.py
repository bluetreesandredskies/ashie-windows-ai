"""Drives the OpenCode CLI: find the folder, run the task, run the project's checks, report back."""
import atexit, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", "dist", "build", "appdata", "$recycle.bin", "windows"}
ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}
JOB = {"proc": None, "busy": False, "stage": "", "start": 0, "stop": False}


def find_exe():
    return shutil.which("opencode") or shutil.which("opencode2")


def _key(s):
    return "".join(ROMAN.get(w, w) for w in re.findall(r"[a-z0-9]+", s.lower()))


def find_folders(place, home=None, depth=3):
    """'gta vi folder', 'music folder on desktop', 'folder x in d drive' -> best matching directories."""
    home = Path(home or Path.home())
    text = place.lower().strip(" .")
    known = {n: [home / n.title(), home / "OneDrive" / n.title()] for n in ("desktop", "documents", "downloads")}
    roots = None
    if m := re.search(r"(?:(?:in|on|from) )?(?:the |my )?\b([a-z]) ?drive\b", text):
        roots, text = [Path(m[1].upper() + ":\\")], text.replace(m[0], " ")
    elif m := re.search(r"(?:in|on|from) (?:the |my )?(desktop|documents|downloads)\b", text):
        roots, text = known[m[1]], text.replace(m[0], " ")
    name = _key(" ".join(w for w in text.split() if w not in ("folder", "the", "my", "of", "called", "named", "in")))
    if not name:
        return []
    if name in known and not roots:
        return [p for p in known[name] if p.is_dir()]
    found = {}
    for root in roots or [*known["desktop"], *known["documents"], home]:
        for cur, dirs, _ in os.walk(root):
            level = len(Path(cur).relative_to(root).parts)
            dirs[:] = [d for d in dirs if d.lower() not in SKIP and not d.startswith(".")]
            for d in dirs:
                k = _key(d)
                score = 2 if k == name else 1 if name in k else 0
                if score:
                    found[Path(cur) / d] = (score, -level)
            if level >= depth - 1:
                dirs[:] = []
    if not found:
        return []
    best = max(s for s, _ in found.values())
    return sorted((p for p in found if found[p][0] == best), key=lambda p: -found[p][1])[:5]


def too_broad(folder, home=None):
    """Never let an auto-approving agent loose on a drive root, the home folder or the whole desktop."""
    p, home = Path(folder).resolve(), Path(home or Path.home()).resolve()
    return (p == Path(p.anchor) or p == home or p in home.parents or "windows" in [x.lower() for x in p.parts]
            or (p.parent in (home, home / "OneDrive") and p.name.lower() in ("desktop", "documents", "downloads")))


def clean(text, limit=3000):
    """opencode is a .cmd file on Windows, so shell characters in spoken text must never reach it."""
    return re.sub(r'[&|<>^%!"`\r\n]+', " ", text).strip()[:limit]


def match_model(spoken, models):
    words = re.findall(r"[a-z]+|\d+", spoken.lower())
    hits = [m for m in models if words and all(w in m.lower() for w in words)]
    return min(hits, key=len) if hits else None


def _run(cmd, folder, timeout):
    proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                            env={**os.environ, "CI": "1"}, start_new_session=os.name != "nt")
    JOB["proc"] = proc
    try:
        return proc.communicate(timeout=timeout)[0], proc.returncode
    except subprocess.TimeoutExpired:
        kill()
        return "timed out", 1


def kill():
    proc = JOB["proc"]
    if not proc or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, 9)


atexit.register(kill)


def models(exe):
    try:
        out = subprocess.run([exe, "models"], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL).stdout
    except Exception:
        return []
    return [l.strip() for l in out.splitlines() if re.fullmatch(r"\s*[\w.-]+/[\w./:#-]+\s*", l)]


def backup(folder, dest, limit=200_000_000):
    """Copy the project (without dependencies) so changes can be undone. None if it's too big."""
    size = 0
    for cur, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP]
        size += sum(os.path.getsize(os.path.join(cur, f)) for f in files if os.path.isfile(os.path.join(cur, f)))
        if size > limit:
            return None
    shutil.copytree(folder, dest, ignore=lambda d, names: [n for n in names if n.lower() in SKIP])
    return Path(dest)


def checks(folder):
    """[(label, command)] that this project itself supports."""
    folder, out = Path(folder), []
    venv = [p for p in (folder / ".venv/Scripts/python.exe", folder / ".venv/bin/python") if p.exists()]
    py = str(venv[0]) if venv else sys.executable
    if any(folder.glob("*.py")) or any(folder.glob("*/*.py")):
        out.append(("Python syntax", [py, "-m", "compileall", "-f", "-q", "-x", r"(venv|node_modules|\.git)", "."]))
        if (folder / "tests").is_dir():
            out.append(("tests", [py, "-m", "pytest", "-q"]))
    npm = shutil.which("npm")
    if npm and (folder / "package.json").exists():
        try:
            scripts = json.loads((folder / "package.json").read_text(encoding="utf-8")).get("scripts", {})
        except Exception:
            scripts = {}
        out += [(f"npm {s}", [npm, "run", s]) for s in ("build", "test") if s in scripts]
    return out


def verify(folder):
    """{label: None if it passed, else the end of the output}."""
    result = {}
    for label, cmd in checks(folder):
        out, code = _run(cmd, folder, 900)
        if "No module named pytest" not in out:
            result[label] = None if code == 0 else out[-1200:]
    return result


def _agent(exe, folder, prompt, model, session):
    cmd = [exe, "run", clean(prompt), "--format", "json", "--auto"]
    cmd += (["--model", model] if model else []) + (["--session", session] if session else [])
    out, code = _run(cmd, folder, 7200)
    words = []
    for line in out.splitlines():
        try:
            event = json.loads(line)
            session = event.get("sessionID") or session
            if event.get("type") == "text":
                words.append(event["part"]["text"])
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
    return code, (words[-1] if words else out[-600:]), session


def job(exe, folder, task, model, report_dir, say, rounds=2):
    JOB.update(busy=True, stop=False, start=time.time(), stage="checking the project before changes")
    try:
        before = verify(folder)
        JOB["stage"] = "OpenCode is working"
        code, reply, session = _agent(exe, folder, task, model, None)
        results = {}
        for attempt in range(rounds + 1):
            if JOB["stop"]:
                return say("OpenCode is stopped. Some files may be half changed.")
            JOB["stage"] = "verifying"
            results = verify(folder)
            broken = {k: v for k, v in results.items() if v and not before.get(k)}       # new failures only
            if code or not broken or attempt == rounds or not session:
                break
            JOB["stage"] = f"OpenCode is fixing failed checks, round {attempt + 1}"
            code, reply, session = _agent(exe, folder, "These checks fail after your change. Fix them without "
                                          "deleting or weakening tests: " + str(broken), model, session)
        failed = [k for k, v in results.items() if v]
        if code:
            verdict = "OpenCode hit an error"
        elif not results:
            verdict = "OpenCode finished, but this project has no checks I can run, so it is unverified"
        elif failed:
            verdict = "OpenCode finished, but these checks fail: " + ", ".join(
                k + (" (failing before too)" if before.get(k) else "") for k in failed)
        else:
            verdict = "OpenCode finished and these checks pass: " + ", ".join(results)
        Path(report_dir).mkdir(parents=True, exist_ok=True)
        report = Path(report_dir) / f"report-{int(JOB['start'])}.md"
        report.write_text(f"# {task}\n\nFolder: {folder}\nModel: {model or 'default'}\n\n{verdict}\n\n"
                          f"## OpenCode said\n{reply}\n\n## Failures\n{ {k: v for k, v in results.items() if v} }\n",
                          encoding="utf-8")
        say(f"{verdict}. It took {max(1, int((time.time() - JOB['start']) / 60))} minutes. "
            f"Try the feature yourself too. The full report is {report}.")
    except Exception as e:
        say(f"The OpenCode job failed: {e}")
    finally:
        JOB.update(busy=False, stage="")


def status():
    if not JOB["busy"]:
        return "No OpenCode job is running."
    return f"{JOB['stage']}, {int((time.time() - JOB['start']) / 60)} minutes so far."


def stop():
    JOB["stop"] = True
    kill()


def command(t):
    """Parse 'open code in <place> and ask it to <task> using <model>' -> dict or None."""
    m = re.fullmatch(r"(?:open|ask|tell|use|run|start) open ?code(?: (?:in|at|inside|on) (?P<place>.+?))?"
                     r"(?:(?: and)?(?: ask(?: it)?)? to (?:make |do )??(?P<task>.+?))?"
                     r"(?: (?:using|with) (?:the )?(?P<model>[\w .:/#-]+?)(?: model)?)?[.?]?", t.strip(), re.I)
    if not m:
        return None
    out = m.groupdict()
    if out["model"] and not re.search(r"(using|with) .*(model|gpt|claude|sonnet|opus|gemini|qwen|kimi|glm|deepseek|/)", t, re.I):
        out["task"], out["model"] = f"{out['task']} with {out['model']}", None    # "a page with a button"
    return out


def start(*args):
    JOB["busy"] = True
    threading.Thread(target=job, args=args, daemon=True).start()
