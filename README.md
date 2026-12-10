# Cherry blossom phenology in Japan

How the timing of cherry bloom in Japan has changed, and how far temperature explains it. The work covers:
- the 1,200-year Kyoto record;
- first and full bloom at 102 JMA stations since 1953;
- daily JMA temperatures at 20 stations and, for the winter study, the full 81-station Somei-yoshino network.

## Layout

| Folder | Contents |
|---|---|
| `scripts/` | Every script that makes a result, table or plot in the reports |
| `data/` | Raw downloads (`data/raw/`, the Kaggle and Aono files, JMA tables) and the result tables the scripts write |
| `plots/` | The 47 plots used in the reports |
| `docs/` | Report sources, research log, claims ledger, data and plot inventories, and the original assignment (`docs/assignment/`) |

Key documents:
- `docs/report.tex`: the final report (25 pages).
- `docs/report_short.tex`: a 15-page version with the same plots. Both include figures as `images/<file>`, so copy the plots into the Overleaf `images/` folder.
- `docs/research_log.md`: every analysis, recorded as H1–H71 before it was run, with its result.
- `docs/claims_ledger.csv`: each reported claim with its data, script and plot.
- `docs/plot_lineage.md`: which script makes each plot.
- `docs/data_inventory.md`: what each data file holds and where it came from.
- `docs/paper_inventory.md`: all interim and final reports, and what was kept for the paper.

## Running the scripts

Python 3.12 with pandas, numpy, scipy, statsmodels, scikit-learn, matplotlib and requests. Run every script from the repository root, for example:

```bash
python3 scripts/winter_cancel_whatif.py
```

Where a figure needs two scripts, the first writes result tables to `data/` and the second draws the plot; `docs/plot_lineage.md` gives the pairs.

### Rebuilding the inputs

The committed tables are enough to rerun every analysis. To rebuild the inputs themselves:

1. `build_station_year_table.py` makes the station-year phenology table from the Kaggle bloom tables.
2. `build_species_audit.py` assigns each station-year's JMA target species. On its first run it downloads eight small JMA pages.
3. `read_jma_obsdl.py data/raw/jma_obsdl/batch*.csv` makes the full-network daily temperature file (66 MB, not committed).
4. `prepare_seasonal_weather.py` and `build_jma_weather_table.py` make the 20-station daily and station-year weather tables.
5. `build_station_move_events.py` lists weather-station moves from JMA's station history.

Steps 2–5 read files that were downloaded from JMA. The download scripts are:
- `fetch_jma_daily_streaming.py`
- `fetch_jma_seasonal_extension.sh`
- `fetch_jma_daily_full_network.py`
- `fetch_jma_daily_extremes.py`
- `resolve_jma_daily_stations.py`

They use the network, at one request per second. The bulk download is described in `docs/jma_bulk_download_steps.md`.
