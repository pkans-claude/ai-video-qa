import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_video_qa import parse_mean_volume, segment_problem


def test_parse_normal_level():
    assert parse_mean_volume("[Parsed_volumedetect_0] mean_volume: -23.5 dB") == -23.5


def test_parse_silence():
    assert parse_mean_volume("mean_volume: -inf dB") == float("-inf")


def test_parse_missing():
    assert parse_mean_volume("no volume here") is None


def test_unmeasurable_third_is_a_problem():
    # Regression: a truncated mix whose audio stream ends early yields no
    # volumedetect measurement in later thirds; that must fail, not pass.
    assert segment_problem("end", None, -50.0, allow_silent=False) is not None
    assert segment_problem("end", None, -50.0, allow_silent=True) is None


def test_silent_and_normal_thirds():
    assert segment_problem("middle", -87.3, -50.0, allow_silent=False) is not None
    assert segment_problem("middle", -21.1, -50.0, allow_silent=False) is None


if __name__ == "__main__":
    test_parse_normal_level()
    test_parse_silence()
    test_parse_missing()
    test_unmeasurable_third_is_a_problem()
    test_silent_and_normal_thirds()
    print("all tests passed")
