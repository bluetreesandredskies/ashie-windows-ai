import onboarding, voice


def go(tmp_path, answers, **kw):
    it, keys = iter(answers), []
    mode = onboarding.run(tmp_path, False, keys.append, ask=lambda q: next(it), show=lambda *a: None,
                          check=lambda k: k.endswith("ok"), **kw)
    return mode, keys


def test_later_asks_again_offline_never(tmp_path):
    assert go(tmp_path, ["", "1", "n"])[0] == "later"
    assert go(tmp_path, ["", "2"])[0] == "offline"
    assert go(tmp_path, [])[0] == "offline"


def test_bad_key_then_good(tmp_path):
    assert go(tmp_path, ["gsk_bad", "gsk_ok", "y", "q"]) == ("online", ["gsk_ok"])


def test_orpheus_chunks_fit_limit():
    assert all(len(c) <= 185 for c in voice.chunks("hello there " * 80 + "x" * 500))
