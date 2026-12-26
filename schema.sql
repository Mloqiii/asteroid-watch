CREATE TABLE asteroids (
    id TEXT PRIMARY KEY,
    name TEXT,
    hazardous INTEGER NOT NULL,   -- NASA's "potentially hazardous" label
    brightness REAL,              -- absolute magnitude H: lower means bigger
    diameter_km REAL,             -- only where it has been measured
    first_seen TEXT               -- date of the oldest known photograph
);

CREATE TABLE passes (
    asteroid_id TEXT NOT NULL,
    passed_at TEXT NOT NULL,      -- UTC
    moon_distances REAL NOT NULL, -- 1 = as far away as the Moon
    nearest REAL NOT NULL,        -- uncertainty range of the distance
    farthest REAL NOT NULL,
    speed_kms REAL NOT NULL,
    brightness REAL,
    PRIMARY KEY (asteroid_id, passed_at)
);

-- warning_days: above 0 = photographed before the day it passed, below 0 = only afterwards
CREATE VIEW pass_details AS
SELECT p.*, a.name, a.diameter_km, a.first_seen,
       COALESCE(a.hazardous, 0) AS hazardous,
       CAST(julianday(date(p.passed_at)) - julianday(a.first_seen) AS INTEGER) AS warning_days
FROM passes p LEFT JOIN asteroids a ON a.id = p.asteroid_id;

-- Asteroids of 140 m or more are roughly those with brightness 22 or lower
CREATE VIEW warning_by_size AS
SELECT CASE WHEN brightness <= 22 THEN 1 WHEN brightness <= 24.25 THEN 2
            WHEN brightness <= 26.2 THEN 3 ELSE 4 END AS size_group,
       COUNT(*) AS passes,
       SUM(warning_days < 0) AS after,
       SUM(warning_days BETWEEN 0 AND 7) AS week,
       SUM(warning_days BETWEEN 8 AND 365) AS year,
       SUM(warning_days > 365) AS longer
FROM pass_details
WHERE passed_at >= '2016' AND passed_at < (SELECT at FROM built)
  AND brightness IS NOT NULL AND first_seen IS NOT NULL
GROUP BY size_group;

-- Older years have had longer for missed asteroids to be found and traced back.
-- Counting only those photographed within 30 days of passing keeps the years comparable.
CREATE VIEW warning_by_year AS
SELECT CAST(substr(passed_at, 1, 4) AS INTEGER) AS year,
       COUNT(*) AS passes,
       SUM(warning_days > 0) AS before,
       SUM(warning_days = 0) AS same_day,
       SUM(warning_days < 0) AS after
FROM pass_details
WHERE moon_distances < 1 AND passed_at < (SELECT at FROM built) AND warning_days >= -30
GROUP BY year;

CREATE TABLE built (at TEXT NOT NULL);
