#!/usr/bin/env python3
"""One-off JMA hourly reconstruction check for Kyoto and Kagoshima (H44).

Uses source hourly temperatures to compare Linvill's sine/log wave and a
piecewise-linear Tmin/Tmax curve against matched hourly observations. Prints
metrics only; it does not fetch data or write result files.
"""

import csv
import datetime as dt
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAILY_FILE = ROOT / "data/jma_daily_extremes.csv"
HOURLY_FILES = {
    "Kyoto-2021/22": ("Kyoto", ROOT / "data/jma_hourly_kyoto_pilot.csv", 35.02),
    "Kyoto-2022/23": ("Kyoto", ROOT / "data/jma_hourly_kyoto_2022_23.csv", 35.02),
    "Kagoshima-2022/23": ("Kagoshima", ROOT / "data/jma_hourly_kagoshima_2022_23.csv", 31.6),
}
CHILL_MIN, CHILL_MAX = 0.0, 7.2


def read_daily():
    result = {}
    with DAILY_FILE.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            site = row["Site Name"]
            if site not in {"Kyoto", "Kagoshima"}:
                continue
            try:
                result[(site, dt.date.fromisoformat(row["Date"]))] = (
                    float(row["Temp_Max_JMA"]), float(row["Temp_Min_JMA"])
                )
            except (ValueError, TypeError):
                continue
    return result


def read_hourly(path):
    # JMA exports are Shift-JIS/CP932 and have five metadata/header rows.
    with path.open(newline="", encoding="cp932") as f:
        rows = list(csv.reader(f))[5:]
    records = []
    for row in rows:
        if len(row) < 4 or not row[0]:
            continue
        timestamp = dt.datetime.strptime(row[0], "%Y/%m/%d %H:%M:%S")
        temp = float(row[1]) if row[1].strip() else None
        records.append((timestamp, temp, row[2].strip(), row[3].strip()))
    return records


def daylength(date, latitude):
    # Stuff & Dale calendar-day approximation used in Linvill (1990), Eq. 3.
    month = date.month + (12 if date.month < 3 else 0)
    climate_day = int(30.6 * month + date.day - 91.3)
    lat = math.radians(latitude)
    if latitude <= 40:
        return 12.14 + 3.34 * math.tan(lat) * math.cos(0.0172 * climate_day - 1.95)
    return 12.25 + ((1.6164 + 1.7643 * math.tan(lat)) ** 2) * math.cos(
        0.0172 * climate_day - 1.95
    )


def linvill_hour(date, hour, tmax, tmin, next_tmin, latitude):
    """Linvill daytime sine and sunset-to-sunrise logarithmic cooling."""
    dl = daylength(date, latitude)
    sunrise, sunset = 12 - dl / 2, 12 + dl / 2
    if sunrise <= hour <= sunset:
        return tmin + (tmax - tmin) * math.sin(math.pi * (hour - sunrise) / (dl + 4))
    if hour > sunset:
        elapsed = hour - sunset
        if elapsed <= 1:
            # Eq. 2 is defined for t > 1; use the sunset value at that boundary.
            elapsed = 1
        ts = tmin + (tmax - tmin) * math.sin(math.pi * dl / (dl + 4))
        night_length = 24 - dl
        return ts - ((ts - next_tmin) / math.log(night_length)) * math.log(elapsed)
    # Hours before sunrise belong to the preceding date's night wave.
    previous = date - dt.timedelta(days=1)
    pdl = daylength(previous, latitude)
    psunset = 12 + pdl / 2
    elapsed = 24 - psunset + hour
    prev_tmax = _DAILY.get((_CURRENT_SITE, previous), (tmax, tmin))[0]
    prev_tmin = _DAILY.get((_CURRENT_SITE, previous), (tmax, tmin))[1]
    pts = prev_tmin + (prev_tmax - prev_tmin) * math.sin(math.pi * pdl / (pdl + 4))
    return pts - ((pts - tmin) / math.log(24 - pdl)) * math.log(max(1.0, elapsed))


def piecewise_hour(date, hour, tmax, tmin, next_tmin, latitude):
    """Linear Tmin one hour before sunrise / Tmax at 14:00 / next Tmin."""
    rise = 12 - daylength(date, latitude) / 2 - 1
    next_rise = 12 - daylength(date + dt.timedelta(days=1), latitude) / 2 - 1 + 24
    peak = 14.0
    if hour < rise:
        prev = date - dt.timedelta(days=1)
        prev_max = _DAILY.get((_CURRENT_SITE, prev), (tmax, tmin))[0]
        prev_peak = 14.0 - 24
        return prev_max + (tmin - prev_max) * (hour - prev_peak) / (rise - prev_peak)
    if hour <= peak:
        return tmin + (tmax - tmin) * (hour - rise) / (peak - rise)
    return tmax + (next_tmin - tmax) * (hour - peak) / (next_rise - peak)


def score(site_label, site, path, latitude, daily):
    global _CURRENT_SITE
    _CURRENT_SITE = site
    source = read_hourly(path)
    times = [r[0] for r in source]
    quality = Counter((r[2], r[3]) for r in source)
    unique = len(set(times))
    gaps = sum((b - a) != dt.timedelta(hours=1) for a, b in zip(times, times[1:]))
    populated = sum(r[1] is not None for r in source)
    # JMA's terminal 00:00 is the preceding observation day's 24:00.
    hourly = {}
    for timestamp, temp, q, hom in source:
        obs_day = timestamp.date() - (dt.timedelta(days=1) if timestamp.hour == 0 else dt.timedelta())
        hour = 24 if timestamp.hour == 0 else timestamp.hour
        hourly[(obs_day, hour)] = temp

    observation_days = {
        timestamp.date() - (dt.timedelta(days=1) if timestamp.hour == 0 else dt.timedelta())
        for timestamp in times
    }
    season_start, season_end = min(observation_days), max(observation_days)
    eval_start, eval_end = season_start + dt.timedelta(days=1), season_end - dt.timedelta(days=1)
    actual, linvill, linear, daily_chill = [], [], [], Counter()
    missing = 0
    for date in (eval_start + dt.timedelta(days=i) for i in range((eval_end - eval_start).days + 1)):
        if (site, date) not in daily or (site, date + dt.timedelta(days=1)) not in daily:
            missing += 1
            continue
        daily_chill[date] = 0
        tmax, tmin = daily[(site, date)]
        next_tmin = daily[(site, date + dt.timedelta(days=1))][1]
        for hour in range(1, 25):
            observed = hourly.get((date, hour))
            if observed is None:
                missing += 1
                continue
            # For hourly 24, the temperature belongs to midnight after date.
            # Its model clock is hour 24, the terminal point of this day's wave.
            lin = linvill_hour(date, float(hour), tmax, tmin, next_tmin, latitude)
            linr = piecewise_hour(date, float(hour), tmax, tmin, next_tmin, latitude)
            actual.append(observed)
            linvill.append(lin)
            linear.append(linr)
            if CHILL_MIN <= observed <= CHILL_MAX:
                daily_chill[date] += 1

    def metrics(pred):
        errors = [p - a for p, a in zip(pred, actual)]
        n = len(errors)
        chill = sum(CHILL_MIN <= p <= CHILL_MAX for p in pred)
        obs_chill = sum(CHILL_MIN <= a <= CHILL_MAX for a in actual)
        daily_errors = []
        for date in daily_chill:
            pred_count = sum(
                CHILL_MIN <= pred[i] <= CHILL_MAX
                for i, (d, h) in enumerate(evaluated_keys)
                if d == date
            )
            daily_errors.append(abs(pred_count - daily_chill[date]))
        return (
            sum(errors) / n,
            sum(abs(e) for e in errors) / n,
            math.sqrt(sum(e * e for e in errors) / n),
            sum((p - sum(pred) / n) * (a - sum(actual) / n) for p, a in zip(pred, actual))
            / math.sqrt(sum((p - sum(pred) / n) ** 2 for p in pred) * sum((a - sum(actual) / n) ** 2 for a in actual)),
            chill,
            obs_chill,
            sum(daily_errors) / len(daily_errors),
        )

    # Keep keys aligned for daily chill-count errors.
    evaluated_keys = []
    # reconstruct aligned key list from the same complete interior calendar
    for date in (eval_start + dt.timedelta(days=i) for i in range((eval_end - eval_start).days + 1)):
        if (site, date) in daily and (site, date + dt.timedelta(days=1)) in daily:
            evaluated_keys.extend((date, h) for h in range(1, 25) if hourly.get((date, h)) is not None)

    print(f"\n{site_label}: records={len(source)}, unique={unique}, gaps={gaps}, populated={populated}, quality/homogeneity={dict(quality)}")
    print(f"  matched={len(actual)} hours; extrema-missing days={missing}; observed chill hours={sum(CHILL_MIN <= a <= CHILL_MAX for a in actual)}")
    for name, values in (("Linvill", linvill), ("piecewise", linear)):
        bias, mae, rmse, corr, chill, obs_chill, day_mae = metrics(values)
        print(f"  {name}: bias={bias:+.3f} MAE={mae:.3f} RMSE={rmse:.3f} r={corr:.4f}; chill={chill} (error {chill-obs_chill:+d}); daily-count MAE={day_mae:.3f}")


_DAILY = read_daily()
for label, (site, path, lat) in HOURLY_FILES.items():
    score(label, site, path, lat, _DAILY)
