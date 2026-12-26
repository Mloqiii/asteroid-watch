import sqlite3
from datetime import datetime, timezone

import pytest

import update

NOW = datetime(2026, 1, 10, tzinfo=timezone.utc)


def asteroid(id, first_seen, h="26", pha="N", diameter=None):
    return dict(pdes=id, name=None, pha=pha, H=h, diameter=diameter, first_obs=first_seen)


def flyby(id, when, moon_distances, h="26"):
    au = str(moon_distances / update.AU_IN_MOON_DISTANCES)
    return dict(des=id, cd=when, dist=au, dist_min=au, dist_max=au, v_rel="10", h=h)


@pytest.fixture
def db():
    db = sqlite3.connect(":memory:")
    update.load(db, [
        asteroid("early", "2025-12-30"), asteroid("same", "2026-01-02"), asteroid("late", "2026-01-05"),
        asteroid("traced", "2025-12-01"), asteroid("big", "1990-01-01", "18", "Y", "1.5"),
    ], [
        flyby("early", "2026-Jan-02 23:59", 0.5), flyby("same", "2026-Jan-02 00:01", 0.9),
        flyby("late", "2026-Jan-02 12:00", 0.2), flyby("traced", "2020-Mar-01 12:00", 0.7),
        flyby("big", "2026-Jan-20 12:00", 5, "18"), flyby("unknown", "2026-Jan-03 12:00", 3),
    ], NOW)
    return db


def test_warning_days_count_calendar_days(db):
    days = dict(db.execute("SELECT asteroid_id, warning_days FROM pass_details"))
    assert (days["early"], days["same"], days["late"], days["unknown"]) == (3, 0, -3, None)


def test_year_view_skips_asteroids_traced_back_years_later(db):
    rows = db.execute("SELECT year, passes, before, same_day, after FROM warning_by_year").fetchall()
    assert rows == [(2026, 3, 1, 1, 1)]


def test_size_view_counts_real_misses_but_not_future_passes(db):
    rows = db.execute("SELECT size_group, passes, after, week FROM warning_by_size").fetchall()
    assert rows == [(3, 4, 2, 2)]


def test_size_estimate():
    low, high = update.size_metres(22, None)
    assert 105 < low < 107 and 236 < high < 238
    assert update.size_metres(18, 1.5) == [1500, 1500]
    assert update.size_metres(None, None) is None


def test_incomplete_data_is_not_published(db):
    with pytest.raises(SystemExit):
        update.check(db)


def test_page_data_cannot_close_the_script_tag():
    assert "</script><b>" not in update.render({"x": "</script><b>"})
