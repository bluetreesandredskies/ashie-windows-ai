import os, sys, tempfile, datetime
os.environ["ASHIE_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import store

NOW = datetime.datetime(2026, 11, 24, 9, 0)


def test_relative_and_clock_times():
    assert store.parse_when("in 20 minutes", NOW) == NOW + datetime.timedelta(minutes=20)
    assert store.parse_when("in half an hour", NOW) == NOW + datetime.timedelta(minutes=30)
    assert store.parse_when("tomorrow at 9", NOW) == datetime.datetime(2026, 11, 25, 9, 0)
    assert store.parse_when("at 6 pm", NOW) == datetime.datetime(2026, 11, 24, 18, 0)
    assert store.parse_when("friday at 5 pm", NOW) == datetime.datetime(2026, 11, 27, 17, 0)
    assert store.parse_when("banana", NOW) is None


def test_word_number_durations():
    # number words beyond "thirty" used to be silently dropped by the regex
    assert store.parse_when("in forty minutes", NOW) == NOW + datetime.timedelta(minutes=40)
    assert store.parse_when("in forty five minutes", NOW) == NOW + datetime.timedelta(minutes=45)
    assert store.parse_when("in sixty seconds", NOW) == NOW + datetime.timedelta(seconds=60)
    assert store.parse_when("in eleven minutes", NOW) == NOW + datetime.timedelta(minutes=11)
    assert store.parse_duration_s("in twelve minutes") == 12 * 60
    assert store.parse_duration_s("in forty-five minutes") == 45 * 60


def test_half_and_quarter_clock_times():
    assert store.parse_when("half past six", NOW) == datetime.datetime(2026, 11, 24, 18, 30)
    assert store.parse_when("half past 6 pm", NOW) == datetime.datetime(2026, 11, 24, 18, 30)
    assert store.parse_when("quarter past nine", NOW) == datetime.datetime(2026, 11, 24, 9, 15)
    assert store.parse_when("tomorrow at quarter to nine", NOW) == datetime.datetime(2026, 11, 25, 8, 45)


def test_split_reminder():
    assert store.split_reminder("remind me to call mom at 6 pm")[:2] == ("call mom", "at 6 pm")
    assert store.split_reminder("remind me in 10 minutes to stretch")[:2] == ("stretch", "in 10 minutes")
    assert store.split_reminder("remind me to stretch every day at 8 am")[2] == "daily"
    assert store.split_reminder("remind me to be nice") is None


def test_reminder_lifecycle_and_repeat():
    past = datetime.datetime.now() - datetime.timedelta(minutes=1)
    once = store.add_reminder("once", past)
    daily = store.add_reminder("daily", past, "daily")
    assert {r["id"] for r in store.due_reminders()} >= {once["id"], daily["id"]}
    store.mark_fired(once["id"]); store.mark_fired(daily["id"])
    by_id = {r["id"]: r for r in store.list_reminders()}
    assert by_id[once["id"]]["done"] is True
    assert by_id[daily["id"]]["done"] is False
    assert datetime.datetime.fromisoformat(by_id[daily["id"]]["due"]) > datetime.datetime.now()


def test_notes_and_tasks():
    n = store.add_note("hello", pinned=True)
    t = store.add_task("buy milk")
    assert store.list_notes()[0]["id"] == n["id"]
    store.update_task(t["id"], done=True)
    assert store.list_tasks()[0]["done"] is True
    assert store.delete_note(n["id"]) and store.delete_task(t["id"])


def test_day_and_time_together():
    assert store.parse_when("tonight at 8", NOW) == datetime.datetime(2026, 11, 24, 20, 0)
    assert store.parse_when("today at 6", NOW) == datetime.datetime(2026, 11, 24, 18, 0)
    assert store.parse_when("at midnight", NOW) == datetime.datetime(2026, 11, 25, 0, 0)
    assert store.split_reminder("remind me to call mom at 6 tomorrow")[:2] == ("call mom", "at 6 tomorrow")
    assert store.split_reminder("remind me tomorrow at half past six to run")[1] == "tomorrow at half past six"


def test_number_parsing_edges():
    assert store.parse_duration_s("set a five minute timer") == 300
    assert store.parse_duration_s("set a second timer for 5 minutes") == 300
    assert store.parse_duration_s("an hour and a half") == 5400
    assert store.spoken_number("forty five") == 45
    assert store.spoken_number("and open") is None
