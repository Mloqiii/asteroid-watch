"""Download NASA/JPL asteroid data, store it in SQLite and build the dashboard."""
import json
import sqlite3
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
API = "https://ssd-api.jpl.nasa.gov/"
AU_IN_MOON_DISTANCES = 149_597_870.7 / 384_400
DAYS_AHEAD = 60
DAYS_BACK = 30


def fetch(path):
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(API + path, timeout=90) as response:
                payload = json.load(response)
            return [dict(zip(payload["fields"], row)) for row in payload["data"]]
        except (OSError, ValueError, KeyError):
            if wait is None:
                raise
            time.sleep(wait)


def number(value):
    return None if value is None else float(value)


def size_metres(brightness, diameter_km):
    """Measured size, or the range from a bright (25% reflective) to a dark (5%) surface."""
    if diameter_km:
        return [diameter_km * 1000] * 2
    if brightness is None:
        return None
    return [1_329_000 / albedo**0.5 * 10 ** (-brightness / 5) for albedo in (0.25, 0.05)]


def load(db, asteroids, passes, now):
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    db.execute("INSERT INTO built VALUES (?)", (now.strftime("%Y-%m-%d %H:%M"),))
    db.executemany(
        "INSERT INTO asteroids VALUES (?, ?, ?, ?, ?, ?)",
        [(a["pdes"], a["name"], a["pha"] == "Y", number(a["H"]), number(a["diameter"]), a["first_obs"])
         for a in asteroids],
    )
    db.executemany(
        "INSERT INTO passes VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(p["des"], datetime.strptime(p["cd"], "%Y-%b-%d %H:%M").strftime("%Y-%m-%d %H:%M"),
          *(float(p[k]) * AU_IN_MOON_DISTANCES for k in ("dist", "dist_min", "dist_max")),
          float(p["v_rel"]), number(p["h"])) for p in passes],
    )
    db.commit()


def summarise(db, now):
    db.row_factory = sqlite3.Row
    start = (now - timedelta(days=DAYS_BACK)).strftime("%Y-%m-%d %H:%M")
    rows = []
    for r in db.execute("SELECT * FROM pass_details WHERE passed_at >= ? ORDER BY passed_at", (start,)):
        rows.append({
            "id": r["asteroid_id"], "name": r["name"], "at": r["passed_at"].replace(" ", "T") + "Z",
            "distance": round(r["moon_distances"], 3), "nearest": round(r["nearest"], 3),
            "farthest": round(r["farthest"], 3), "speed": round(r["speed_kms"], 1),
            "size": size_metres(r["brightness"], r["diameter_km"]),
            "hazardous": bool(r["hazardous"]), "warning": r["warning_days"],
        })
    inside = db.execute(
        "SELECT COUNT(*) AS passes, SUM(hazardous) AS hazardous FROM pass_details "
        "WHERE moon_distances < 1 AND passed_at < (SELECT at FROM built)").fetchone()
    return {
        "built": now.strftime("%Y-%m-%dT%H:%MZ"),
        "passes": rows,
        "bySize": [dict(r) for r in db.execute("SELECT * FROM warning_by_size ORDER BY size_group")],
        "byYear": [dict(r) for r in db.execute("SELECT * FROM warning_by_year WHERE year >= 2006 ORDER BY year")],
        "insideMoon": dict(inside),
    }


def check(db):
    """Stop before publishing if NASA sent incomplete data; the last good page stays online."""
    asteroids, passes, unmatched = db.execute(
        "SELECT (SELECT COUNT(*) FROM asteroids), (SELECT COUNT(*) FROM passes), "
        "(SELECT COUNT(*) FROM pass_details WHERE first_seen IS NULL)").fetchone()
    if asteroids < 40_000 or passes < 20_000 or unmatched > passes * 0.01:
        raise SystemExit(f"Incomplete data: {asteroids} asteroids, {passes} passes, {unmatched} unmatched")
    return asteroids, passes


def render(summary):
    data = json.dumps(summary, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "dashboard.html").read_text(encoding="utf-8").replace("__DATA__", data)


def main():
    now = datetime.now(timezone.utc)
    until = (now + timedelta(days=DAYS_AHEAD)).date()
    passes = fetch(f"cad.api?date-min=2000-01-01&date-max={until}&dist-max=0.05")
    asteroids = fetch("sbdb_query.api?fields=pdes,name,pha,H,diameter,first_obs&sb-group=neo")
    (ROOT / "data").mkdir(exist_ok=True)
    path = ROOT / "data" / "asteroids.db"
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    load(db, asteroids, passes, now)
    counts = check(db)
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site" / "index.html").write_text(render(summarise(db, now)), encoding="utf-8")
    db.close()
    print("Built site/index.html from {:,} asteroids and {:,} passes".format(*counts))


if __name__ == "__main__":
    main()
