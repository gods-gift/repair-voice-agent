"""Fast checks. They need the databases but not the language model."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg.errors import UniqueViolation

from agent import rules
from agent.graph import build_call_graph
from agent.phone import ScriptedPhone
from agent.store import Store
from agent.times import read_time


@pytest.fixture
def store():
    s = Store()
    s.reset()
    return s


class BrokenBrain:
    def extract(self, *_):
        raise ConnectionError("model server is down")

    answer = extract


def call(store, visit_id, keys, says, brain=None):
    visit = next(v for v in store.visits() if v["id"] == visit_id)
    graph = build_call_graph(store, brain or BrokenBrain())
    return graph.invoke({"visit": visit}, {"configurable": {"phone": ScriptedPhone(keys, says)}})


def test_database_refuses_a_double_booking(store):
    with pytest.raises(UniqueViolation):
        store.pg.execute("INSERT INTO schedule (visit_date, technician_id, slot, customer_id) "
                         "VALUES (%s, 'T1', '09-11', 'C-W1')", (store.day,))


def test_two_calls_race_for_the_last_place(store):
    # 14-16 has one free technician; two customers ask at the same moment, 20 times.
    for _ in range(20):
        store.reset()
        with ThreadPoolExecutor(2) as pool:
            got = list(pool.map(lambda v: Store().move_visit(v, "14-16"), ["V1", "V2"]))
        assert sorted(got) == [False, True]


def test_every_attempt_is_saved(store):
    call(store, "V1", ["7", None], [])
    rows = store.pg.execute("SELECT key_pressed, result FROM call_responses ORDER BY id").fetchall()
    assert rows == [{"key_pressed": "7", "result": "wrong_key"}, {"key_pressed": None, "result": "no_answer"}]


def test_model_failure_goes_to_a_human(store):
    end = call(store, "V1", ["1"], ["Fridge is not cooling"])
    assert (end["outcome"], end["human_kind"]) == ("on_hold", "system_error")


def test_danger_works_even_when_the_model_is_down(store):
    end = call(store, "V1", ["1"], ["मशीन से धुआं निकल रहा है"])
    assert end["human_kind"] == "urgent"


def test_do_not_call_is_remembered(store):
    call(store, "V1", ["1"], ["Do not call me again"])
    phone_keys = ["1"]
    end = call(store, "V1", phone_keys, [])
    assert end["human_kind"] == "do_not_call" and "transcript" not in {k for k, v in end.items() if v}


@pytest.mark.parametrize("text, danger", [
    ("There is a burning smell", True), ("जलने की बदबू आ रही है", True), ("switch se chingari nikli", True),
    ("near the fire station", False), ("जलाराम मंदिर के पास", False), ("स्कूल से आगे", False)])
def test_danger_words(text, danger):
    assert rules.is_danger(text) == danger


@pytest.mark.parametrize("text, stop", [
    ("Do not call me again", True), ("मुझे फोन मत करना", True), ("don't call before 10", False)])
def test_stop_calling_words(text, stop):
    assert rules.wants_no_calls(text) == stop


@pytest.mark.parametrize("words, slot", [
    ("10 am", "09-11"), ("12 baje", "11-13"), ("4 pm to 6 pm", "16-18"), ("दोपहर ३ बजे", "14-16"),
    ("same time", "11-13"), ("after lunch, maybe", "vague"), ("in the evening", "vague"), ("7 pm", "vague"),
    ("1 pm", "vague"), ("parso", "other_day"), (None, "not_said")])
def test_time_words(words, slot):
    assert read_time(words, booked="11-13", heard=words or "") == slot


def test_time_words_the_customer_never_said():
    assert read_time("2 pm", booked="11-13", heard="दोपहर 3 बजे आइए") == "vague"
