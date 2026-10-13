"""Tasten und Wurfprotokoll, ohne Fenster und ohne Hardware."""

import csv

from dartcontrol.config import load_config
from dartcontrol.machine import AxisState
from dartcontrol.sequence import Phase
from dartcontrol.station import KEY_ENTER, KEY_ESC, KEY_LEFT, KEY_SPACE, Station, ascii_text
from dartcontrol.throwlog import ThrowLog, ThrowRow

CONFIG = load_config(use_local=False)


class FakeMachine:
    def __init__(self, ready=True):
        self.axes = {"Pan": AxisState(5.4, 24, True), "Tilt": AxisState(2.2, 2001, True)}
        self.calls = []
        self.fired = 0
        self.fire_problem = None
        self.restarts = 0
        self.error = None
        self.message = ""
        self._ready = ready

    def ready_to_fire(self):
        return None if self._ready else "Die Maschine faehrt noch."

    def jog(self, axis, delta):
        self.calls.append(("jog", axis, delta))

    def home(self):
        self.calls.append(("home",))

    def fire(self):
        self.calls.append(("fire",))

    def emergency_stop(self):
        self.calls.append(("stop",))

    def power_off(self):
        self.calls.append(("power_off",))


def make_station(tmp_path, ready=True):
    return Station(FakeMachine(ready), None, CONFIG, ThrowLog(tmp_path / "wuerfe.csv"), tmp_path, show=False)


def test_keys_move_and_home(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(KEY_LEFT, 0.0)
    st._handle_key(ord("W"), 0.0)          # Grossbuchstabe geht auch
    st._handle_key(ord("h"), 0.0)
    assert st.machine.calls == [("jog", "Pan", -0.225), ("jog", "Tilt", 1.0), ("home",)]


def test_space_starts_countdown_and_any_key_aborts(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(KEY_SPACE, 0.0)
    assert st.sequence.phase == Phase.COUNTDOWN
    st._handle_key(KEY_LEFT, 0.5)            # irgendeine Taste
    assert st.sequence.phase == Phase.IDLE
    assert ("fire",) not in st.machine.calls
    assert ("jog", "Pan", -0.225) not in st.machine.calls   # die Taste wirkt nur als Abbruch


def test_escape_during_countdown_also_stops(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(KEY_SPACE, 0.0)
    st._handle_key(KEY_ESC, 0.5)
    assert st.sequence.phase == Phase.IDLE
    assert st.machine.calls == [("stop",)]


def test_space_refused_when_not_ready(tmp_path):
    st = make_station(tmp_path, ready=False)
    st._handle_key(KEY_SPACE, 0.0)
    assert st.sequence.phase == Phase.IDLE
    assert "faehrt noch" in st.notice


def test_quit(tmp_path):
    assert make_station(tmp_path)._handle_key(ord("q"), 0.0) == "quit"


def test_measure_without_camera_writes_row(tmp_path):
    st = make_station(tmp_path)
    st._measure()
    with open(tmp_path / "wuerfe.csv", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert rows[0][0] == "wurf" and rows[1][0] == "1"
    assert rows[1][2] == "5.400" and rows[1][3] == "24"


def test_throwlog_deviation(tmp_path):
    log = ThrowLog(tmp_path / "w.csv")
    row = ThrowRow(1, 5.4, 24, 14.5, 13191, True, "Treffer T20", "T20", 3.0, 100.0, "T20", (0.0, 103.0))
    log.add(row)
    assert row.deviation_mm == (3.0, -3.0)
    text = (tmp_path / "w.csv").read_text(encoding="utf-8-sig")
    assert text.count("﻿") == 0 and "3.0;-3.0" in text


def test_ascii_text():
    assert ascii_text("Auslösen «jetzt» – Grösse") == 'Ausloesen "jetzt" - Groesse'


def test_emergency_stop_pauses_until_space(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(ord("x"), 0.0)
    assert st.paused and ("stop",) in st.machine.calls
    st._handle_key(KEY_SPACE, 0.1)                 # erste Leertaste: nur weitermachen, nicht schiessen
    assert not st.paused and st.aim_needed
    assert st.sequence.phase == Phase.IDLE
    st._handle_key(KEY_SPACE, 0.2)                 # zweite Leertaste: Countdown
    assert st.sequence.phase == Phase.COUNTDOWN


def test_click_during_countdown_aborts(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(KEY_SPACE, 0.0)
    st.click(100, 100)
    assert st.sequence.phase == Phase.IDLE


def test_quit_waits_while_shot_is_running(tmp_path):
    st = make_station(tmp_path)
    st._handle_key(KEY_SPACE, 0.0)
    st.sequence.tick(st.clock() + 3.0, 0)          # Countdown vorbei -> löst aus
    assert st.sequence.phase == Phase.FIRING
    assert st._handle_key(ord("q"), 3.1) is None
    assert "warten" in st.notice


def test_sound_and_recalibrate_keys(tmp_path):
    st = make_station(tmp_path)
    assert not st.sound.enabled                    # ohne Fenster (Tests) immer stumm
    st._handle_key(ord("v"), 0.0)
    assert st.sound.enabled and "an" in st.notice
    st.sound.enabled = False
    st._handle_key(ord("k"), 0.0)
    assert st.aim_needed and "kalibrieren" in st.notice


def test_field_words():
    from dartcontrol.sound import field_words
    assert [field_words(n) for n in ("T20", "D5", "S12", "SB", "DB", "MISS")] == \
        ["Triple zwanzig", "Doppel fünf", "zwölf", "Single Bull", "Bullseye", "Daneben"]


def test_space_after_emergency_stop_never_fires_even_with_pending_shot(tmp_path):
    from dartcontrol.camera import ShotResult
    from dartcontrol.station import PendingShot

    st = make_station(tmp_path)
    st.pending = PendingShot(5.4, 14.5, 24, 13191, ShotResult(False, "nicht erkannt"), "BULL", (0.0, 0.0), "")
    st._handle_key(ord("x"), 0.0)                  # Not-Stopp während «Kein Dart erkannt»
    st._handle_key(KEY_SPACE, 0.1)
    assert st.sequence.phase == Phase.IDLE         # kein Countdown, nur weitermachen
    assert not st.paused and st.pending is None and st.aim_needed


def test_after_the_shot_motors_go_off_and_enter_powers_up(tmp_path):
    """Wunsch 13.10.2026: nach der Messung stromlos (laden, Maschine bewegen), Enter = einschalten + Referenzfahrt."""
    st = make_station(tmp_path)
    assert CONFIG.motors_off_after_shot
    st._measure()                                   # ohne Kamera: Wurf wird trotzdem festgehalten
    assert st.unpowered and ("power_off",) in st.machine.calls
    st._handle_key(KEY_SPACE, 0.0)                  # Leertaste löst stromlos nie aus
    assert st.sequence.phase == Phase.IDLE and "Enter" in st.notice
    assert ("home",) not in st.machine.calls        # ohne Enter fährt nichts
    st._handle_key(KEY_ENTER, 0.2)
    assert not st.unpowered and st.machine.calls[-1] == ("home",) and st.aim_needed
