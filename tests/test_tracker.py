from tracker import FaceTransform, next_timestamp_ms, select_largest, smooth_transform


def face(x=10, y=20, w=100, h=120, roll=0, timestamp=1):
    return FaceTransform(x, y, w, h, roll, timestamp_ms=timestamp)


def test_selects_largest_face():
    assert select_largest([face(w=20, h=20), face(w=50, h=50)]).width == 50


def test_smoothing_uses_previous_weight():
    result = smooth_transform(face(x=0), face(x=100, timestamp=2), .75)
    assert result.x == 25
    assert result.timestamp_ms == 2


def test_timestamp_is_strictly_monotonic_when_clock_value_repeats_or_regresses():
    assert next_timestamp_ms(100, 99) == 100
    assert next_timestamp_ms(100, 100) == 101
    assert next_timestamp_ms(98, 100) == 101
