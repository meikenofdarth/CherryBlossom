"""Stress-test season-matched duration-temperature windows."""

from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data/jma_daily_nov_may_available.csv"
PHENOLOGY = ROOT / "data/station_year_phenology.csv"
OUT = ROOT / "data/station_seasonal_window_robustness.csv"
PERIODS = [(1954, 1980), (1954, 1990), (1954, 2000)]
COVERAGE = [.90, .95, .99]
TEST_START, TEST_END = 1991, 2024


def ref_date(values):
    dates = pd.to_datetime(values, errors="coerce").dropna()
    ref = pd.to_datetime(dates.dt.strftime("2001-%m-%d"), errors="coerce")
    if len(ref) < 15:
        return None
    return pd.Timestamp("2001-01-01") + pd.Timedelta(days=int(ref.dt.dayofyear.median())-1)


def main():
    daily = pd.read_csv(DAILY)
    daily["Date"] = pd.to_datetime(daily["Date"], format="mixed", errors="coerce").dt.normalize()
    daily["Temp"] = pd.to_numeric(daily["Temp"], errors="coerce")
    weather = {s:g.set_index("Date")["Temp"].sort_index() for s,g in daily.dropna(subset=["Date","Temp"]).groupby("Site Name")}
    ph = pd.read_csv(PHENOLOGY)
    ph["Year"] = pd.to_numeric(ph["Year"], errors="coerce")
    ph["First_DT"] = pd.to_datetime(ph["First_DT"], errors="coerce")
    ph["Full_DT"] = pd.to_datetime(ph["Full_DT"], errors="coerce")
    rows = []
    for lo, hi in PERIODS:
        for site, obs in ph.groupby("Site Name"):
            if site not in weather:
                continue
            hist = obs[obs.Year.between(lo, hi)]
            first, full = ref_date(hist.First_DT), ref_date(hist.Full_DT)
            if first is None or full is None:
                continue
            windows = {"Nov_to_first": (pd.Timestamp("2001-11-01"), first),
                       "last30_before_first": (first-pd.Timedelta(days=30), first-pd.Timedelta(days=1)),
                       "first_to_full": (first, full)}
            w = weather[site]
            for cov in COVERAGE:
                for _, row in obs[obs.Year.between(TEST_START, TEST_END)].iterrows():
                    year = int(row.Year)
                    if pd.isna(row.Duration_Days):
                        continue
                    daily_values = {}
                    febmar = w[(w.index.year==year)&w.index.month.isin([2,3])]
                    if len(febmar) >= 50:
                        daily_values["legacy_Feb_Mar"] = float(febmar.mean())
                    for label, (a,b) in windows.items():
                        start = pd.Timestamp(year=year-1 if a.month>=11 else year, month=a.month, day=a.day)
                        end = pd.Timestamp(year=year, month=b.month, day=b.day)
                        expected = pd.date_range(start, end)
                        values = w.reindex(expected)
                        if values.notna().mean() >= cov:
                            daily_values[label] = float(values.mean())
                    for window, temp in daily_values.items():
                        rows.append({"station":site,"year":year,"duration_days":float(row.Duration_Days),
                                     "window":window,"temperature_c":temp,"climatology_start":lo,
                                     "climatology_end":hi,"minimum_coverage":cov})
    panel = pd.DataFrame(rows)
    panel.to_csv(OUT.with_name("station_seasonal_window_robustness_panel.csv"), index=False)
    summaries=[]
    for keys,g in panel.groupby(["window","climatology_start","climatology_end","minimum_coverage"]):
        site_slopes=[]
        for _, sg in g.groupby("station"):
            if len(sg)<10 or sg.temperature_c.nunique()<2:
                continue
            x=sg.temperature_c.to_numpy(float); y=sg.duration_days.to_numpy(float)
            yr=sg.year.to_numpy(float)
            design=np.column_stack([np.ones(len(x)),x,yr-yr.mean()])
            slope=float(np.linalg.lstsq(design,y,rcond=None)[0][1])
            site_slopes.append((sg.station.iloc[0],slope))
        vals=np.array([x[1] for x in site_slopes])
        summaries.append({"window":keys[0],"climatology_start":keys[1],"climatology_end":keys[2],
                          "minimum_coverage":keys[3],"n_stations":len(vals),
                          "median_year_adjusted_slope":float(np.median(vals)) if len(vals) else np.nan,
                          "positive_station_slopes":int((vals>0).sum()),
                          "negative_station_slopes":int((vals<0).sum())})
    pd.DataFrame(summaries).to_csv(OUT,index=False)
    print(pd.DataFrame(summaries).to_string(index=False))
    print(f"Wrote {OUT.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
