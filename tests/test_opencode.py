import os, sys

import opencode


def test_commands():
    c = opencode.command("open opencode in folder x in D drive and ask it to make dark mode using claude sonnet")
    assert (c["place"], c["task"], c["model"]) == ("folder x in D drive", "make dark mode", "claude sonnet") or \
           (c["place"], c["task"], c["model"]) == ("folder x in D drive", "dark mode", "claude sonnet")
    assert opencode.command("open open code in gta vi folder")["task"] is None
    assert opencode.command("ask opencode in app to add a page with a button")["model"] is None
    assert opencode.command("open notepad") is None


def test_folders_and_safety(tmp_path):
    (tmp_path / "Desktop" / "Music").mkdir(parents=True)
    (tmp_path / "Documents" / "games" / "GTA 6").mkdir(parents=True)
    assert opencode.find_folders("music folder on desktop", tmp_path)[0].name == "Music"
    assert opencode.find_folders("folder of gta vi", tmp_path)[0].name == "GTA 6"
    assert opencode.too_broad(tmp_path, tmp_path) and opencode.too_broad(tmp_path / "Desktop", tmp_path)
    assert not opencode.too_broad(tmp_path / "Desktop" / "Music", tmp_path)
    assert "&" not in opencode.clean('x & del "y" | z')


def test_job_fixes_a_broken_change(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    (project / "a.py").write_text("x = 1\n")
    fake = tmp_path / "opencode"                  # first run breaks the code, the follow-up repairs it
    fake.write_text(f"#!{sys.executable}\nimport sys, json\n"
                    "open('a.py','w').write('x = 2' if '--session' in sys.argv else 'def (')\n"
                    "print(json.dumps({'type':'text','sessionID':'s1','part':{'text':'ok'}}))\n")
    fake.chmod(0o755)
    said = []
    if os.name == "nt":
        return
    opencode.job(str(fake), str(project), "change x", None, tmp_path / "r", said.append)
    assert "checks pass" in said[0] and (project / "a.py").read_text() == "x = 2"
