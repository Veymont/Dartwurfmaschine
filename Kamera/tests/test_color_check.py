"""Tests für die Farbprüfung (Zweitmeinung)."""

import math

import numpy as np

from dartvision.color_check import (BLACK, CREAM, GREEN, RED, check_field, check_grid, classify,
                                    expected_color)
from dartvision.config import load_config
from dartvision.geometry import Field, boundary_distance, field_center, score_field
from dartvision.synthetic import SyntheticSource


def patch(bgr):
    return np.full((5, 5, 3), bgr, np.uint8)


def test_classify_typical_colors():
    # gemessene Farben (BGR) von der Webcam und vom Handy
    assert classify(patch((40, 30, 150))) == RED
    assert classify(patch((40, 50, 15))) == GREEN       # dunkles Grün der Webcam
    assert classify(patch((5, 5, 8))) == BLACK
    assert classify(patch((150, 175, 190))) == CREAM


def test_expected_colors():
    assert expected_color(20, "single") == BLACK
    assert expected_color(20, "triple") == RED
    assert expected_color(1, "single") == CREAM
    assert expected_color(1, "double") == GREEN


def _frame():
    config = load_config(overrides={"synthetic": {"width": 1280, "height": 720}})
    frame = SyntheticSource(config, seed=3).read()
    return config, frame


def test_grid_check_detects_wrong_grid():
    config, frame = _frame()
    image_to_board = np.linalg.inv(frame.truth.board_to_image)
    assert check_grid(frame.image, image_to_board, config.rings).fraction > 0.9
    a = math.radians(18)  # ein Segment verdreht
    rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    assert check_grid(frame.image, rot @ image_to_board, config.rings).fraction < 0.2


def test_field_check_on_empty_field():
    config, frame = _frame()
    image_to_board = np.linalg.inv(frame.truth.board_to_image)
    x, y = field_center("T20", config.rings)  # Mitte von T20, dort steckt kein Dart
    fld = score_field(x, y, config.rings)
    bd = boundary_distance(x, y, config.rings)
    assert check_field(frame.image, image_to_board, (x, y), fld, bd).verdict == "passt"
    wrong = Field("S20", 20, 1, 20)  # Single statt Triple: schwarz statt rot erwartet
    assert check_field(frame.image, image_to_board, (x, y), wrong, bd).verdict == "passt nicht"
