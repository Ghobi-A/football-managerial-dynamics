import pandas as pd

from touchline_dynamics.research.spatial import zone, zone_mix_permutation


def test_zones_follow_pitch_markings():
    assert zone(102, 34) == "six_yard"
    assert zone(95, 34) == "central_box"
    assert zone(95, 15) == "wide_box"
    assert zone(80, 34) == "outside_box"


def test_identical_mix_is_not_significant():
    shots = pd.DataFrame({"match_id": list("aabb"), "zone": ["six_yard", "outside_box"] * 2})
    labels = pd.Series({"a": "x", "b": "y"})
    result = zone_mix_permutation(shots, labels, "x", "y", draws=200)
    assert result["tv_distance"] == 0 and result["p_value"] == 1
