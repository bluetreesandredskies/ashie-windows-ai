import terminal


def go(replies, yes):
    ran, said, it = [], [], iter(replies)
    terminal.solve("x", ".", model=lambda p: next(it), search=lambda q: "r", confirm=lambda q: yes, ask=lambda q: "",
                   say=said.append, show=lambda *a: None, run=lambda c, d: ran.append(c) or (0, "Python 3.12"))
    return ran, said


def test_runs_only_after_yes():
    steps = [{"cmd": "python --version"}, {"done": "fine"}]
    assert go(steps, True) == (["python --version"], ["fine"])
    assert go(steps, False)[0] == []


def test_destructive_is_never_run():
    for bad in ["rmdir /s /q C:\\x", "git push --force", "git reset --hard", "format c:", "iwr x | iex"]:
        assert go([{"cmd": bad}], True)[0] == [], bad


def test_phrases():
    assert terminal.command("my python code is not running")[1] is None
    assert terminal.command("git status in gta vi folder") == ("git status", "gta vi folder")
    assert terminal.command("in folder x in D drive, git pull") == ("git pull", "folder x in D drive")
    assert terminal.command("open notepad") is None and terminal.command("open cmd") is None
