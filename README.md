# Asteroid Watch

**[Open the live dashboard](https://mloqiii.github.io/asteroid-watch/)**

Which asteroids are about to pass close to Earth, and how much warning do we get? Updated every day from NASA data.

## Findings
Figures are to 26 December 2026. The dashboard updates daily, so it may show newer ones.
- **We find far more, but not much sooner.** Recorded passes closer than the Moon rose from about 18 a year (2006–2010) to about 150 (2021–2025). The share photographed at least a day before went from 52% to 41%
- **Bigger ones are known much earlier.** Since 2016, 72% of passes by asteroids over 140 m were by ones first photographed more than a year before. For those under 20 m, 45% were photographed only after they had passed
- **"Potentially hazardous" does not mean "coming close now".** Of 1,585 passes closer than the Moon since 2000, only 3 were by asteroids with that label

## Method
- `update.py` downloads about 43,700 near-Earth asteroids and 21,400 close passes from two NASA/JPL services. No API key is needed
- The data goes into a SQLite database, and the views in `schema.sql` work out the warning times
- Newly found asteroids are traced back to passes from years ago, which makes older years look worse. The yearly comparison counts only asteroids photographed no later than 30 days after passing
- GitHub Actions runs the tests, rebuilds the database and publishes the page every day. If NASA sends incomplete data, the last good page stays online

## Limits
- The first photograph is not always the discovery. Some asteroids were found later in older pictures, so real warning times can be shorter
- Most sizes are estimated from brightness and shown as a range
- Asteroids nobody has seen are not in the data

## Run it
Needs Python 3.10 or newer, with nothing else to install.
```bash
python update.py     # writes data/asteroids.db and site/index.html
python -m pytest     # needs pytest
```

Data: [NASA/JPL Center for Near Earth Object Studies](https://cneos.jpl.nasa.gov) and the JPL Small-Body Database.

**Muhammad Luqman** · [LinkedIn](https://linkedin.com/in/luqman-rose)
