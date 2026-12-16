"""Smallest runnable self-check for see_lection_local.py's parsing logic.
No network, no Twitch connection. Run: python test_see_lection_local.py
"""
from see_lection_local import _map_release


def test_map_release_basic():
    item = {
        "id": 42,
        "basic_information": {
            "title": "Hidden Camera",
            "year": 1996,
            "artists": [{"name": "Photek"}],
            "formats": [{"name": "Vinyl, 12\""}],
            "labels": [{"catno": "SOURCE 1"}],
        },
    }
    out = _map_release(item)
    assert out == {
        "id": 42,
        "artist": "Photek",
        "title": "Hidden Camera",
        "year": 1996,
        "format": "Vinyl, 12\"",
        "catno": "SOURCE 1",
    }, out


def test_map_release_missing_fields():
    item = {"id": 7, "basic_information": {}}
    out = _map_release(item)
    assert out["artist"] == ""
    assert out["catno"] == ""
    assert out["year"] is None


def test_map_release_multiple_artists():
    item = {
        "id": 8,
        "basic_information": {
            "title": "Brown Paper Bag",
            "artists": [{"name": "Roni Size"}, {"name": "Reprazent"}],
        },
    }
    out = _map_release(item)
    assert out["artist"] == "Roni Size, Reprazent", out


if __name__ == "__main__":
    test_map_release_basic()
    test_map_release_missing_fields()
    test_map_release_multiple_artists()
    print("all checks passed")
