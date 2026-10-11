"""Ablauf eines Schusses: Countdown, Auslösen, Warten, Messen."""

from dartcontrol.sequence import Phase, ShotSequence


def test_full_shot():
    s = ShotSequence(countdown_seconds=3, settle_seconds=1.5)
    s.start(now=0.0)
    assert s.phase == Phase.COUNTDOWN
    assert [s.remaining(t) for t in (0.0, 0.5, 1.2, 2.9)] == [3, 3, 2, 1]
    assert s.tick(2.9, fired_count=0) is None
    assert s.tick(3.0, fired_count=0) == "fire"
    assert s.tick(3.1, fired_count=0) is None          # Arduino hat noch nicht bestätigt
    assert s.tick(3.5, fired_count=1) is None          # ausgelöst -> warten
    assert s.phase == Phase.SETTLING
    assert s.tick(4.9, fired_count=1) is None
    assert s.tick(5.0, fired_count=1) == "measure"
    assert s.phase == Phase.IDLE


def test_any_key_aborts_countdown():
    s = ShotSequence(3, 1.5)
    s.start(0.0, warning="ACHTUNG")
    s.abort()
    assert s.phase == Phase.IDLE and s.warning is None
    assert s.tick(10.0, fired_count=0) is None         # löst nie aus


def test_abort_after_firing_has_no_effect():
    s = ShotSequence(3, 1.5)
    s.start(0.0)
    assert s.tick(3.0, 0) == "fire"
    s.abort()
    assert s.phase == Phase.FIRING


def test_fire_error_returns_to_idle():
    s = ShotSequence(3, 1.5)
    s.start(0.0)
    s.tick(3.0, 0)
    assert s.tick(3.2, 0, fire_error="nicht referenziert") is None
    assert s.phase == Phase.IDLE
    assert "fehlgeschlagen" in s.message


def test_fire_timeout():
    s = ShotSequence(3, 1.5)
    s.start(0.0)
    s.tick(3.0, 0)
    s.tick(3.0 + ShotSequence.FIRE_TIMEOUT + 0.1, 0)
    assert s.phase == Phase.IDLE
