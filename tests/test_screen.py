import re
from unittest.mock import MagicMock
import screen


def drive(actions, window="Notepad", yes=False, move_mouse=False, **kw):
    pg, said, asked, pos = MagicMock(), [], [], [0, 0]
    pg.size.return_value = (1920, 1080)
    pg.position.side_effect = lambda: tuple(pos)
    pg.moveTo.side_effect = lambda x, y, **k: pos.__setitem__(slice(None), [x, y])
    pg.screenshot.return_value.convert.return_value.save.side_effect = lambda b, *a, **k: b.write(b"x")
    queue = list(actions)

    def model(prompt, jpeg):
        if move_mouse:
            pos[0] += 500
        return queue.pop(0)
    screen.time.sleep = lambda s: None
    screen.run("goal", pg=pg, model=model, elements=lambda: [("Delete all", (0, 0, 100, 40))], title=lambda: window,
               confirm=lambda q: asked.append(q) or yes, ask=MagicMock(), say=said.append, type_text=MagicMock(),
               open_app=MagicMock(), open_url=MagicMock(), risky_words=re.compile("delete|send", re.I),
               message_windows=re.compile("mail", re.I), **kw)
    return pg, said, asked


DONE = {"tool": "done", "summary": "ok"}


def test_click_by_coordinates():
    pg, said, _ = drive([{"tool": "click", "x": 500, "y": 500, "target": "Save"}, DONE])
    pg.moveTo.assert_called_with(960, 540, duration=0.2)
    assert pg.click.called and said == ["ok"]


def test_risky_click_needs_yes():
    pg, _, asked = drive([{"tool": "click", "id": 0}])
    assert asked and not pg.click.called


def test_point_only_never_clicks():
    pg, said, _ = drive([{"tool": "click", "x": 100, "y": 100, "why": "open menu"}], act=False)
    assert not pg.click.called and said[0].startswith("Next: open menu")


def test_user_mouse_takes_over():
    pg, said, _ = drive([{"tool": "click", "x": 1, "y": 1}], move_mouse=True)
    assert not pg.click.called and "stopped" in said[0]


def test_bad_target_is_not_clicked():
    pg, _, _ = drive([{"tool": "click", "id": -1}, {"tool": "click", "x": 5000, "y": 1}, DONE])
    assert not pg.click.called
