"""Weather-station relocations from JMA's station metadata, for the 20 daily-weather stations.

Inputs (raw JMA files, downloaded with):
    curl -fL 'https://www.data.jma.go.jp/stats/data/mdrr/chiten/meta/smaster.index.zip' -o data/jma_station_metadata.zip
    curl -fL 'https://www.data.jma.go.jp/stats/data/mdrr/chiten/meta/discnt_sfc.csv' -o data/jma_station_discontinuities.csv
plus data/jma_daily_station_ids.csv and data/station_year_phenology.csv.

Writes:
    data/jma_weather_station_move_events.csv     one row per whole-site move (JMA class 10), 1953-2024;
                                                 read by scripts/chill_threshold_full.py
    data/jma_weather_station_history_summary.csv one row per station

File format: https://www.data.jma.go.jp/stats/data/mdrr/man/surface_discon_format.pdf
First run as an inline command on 2026-12-01; this file restores that code.
"""
import csv
import os
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

os.chdir(Path(__file__).resolve().parents[1])

CODE_MEANING = {'0': 'No event flagged for this element', '1': 'Statistical break', '2': 'Series connection',
                '3': 'Relocation correction', '4': 'Instrument correction',
                '5': 'Connection; relocation-correction data being accumulated', '8': 'Partial suspension',
                '9': 'Observation ended'}
SOURCE = ('data/jma_station_discontinuities.csv; data/jma_station_metadata.zip; '
          'JMA format https://www.data.jma.go.jp/stats/data/mdrr/man/surface_discon_format.pdf')


def main():
    idrows = list(csv.DictReader(Path('data/jma_daily_station_ids.csv').open(newline='', encoding='utf-8-sig')))
    block_to_row = {r['Block_No']: r for r in idrows}
    block_by_suffix = {r['Block_No'][-3:]: r for r in idrows}

    # Check the station numbers against JMA's station list by Japanese name.
    metadata_by_sid = {}
    with ZipFile('data/jma_station_metadata.zip') as z:
        for line in z.read('smaster.index').splitlines():
            sid = line[:3].decode('ascii', 'ignore')
            if sid in block_by_suffix:
                name = line[80:92].decode('shift_jis', 'replace').replace('　', ' ').strip()
                if name:
                    metadata_by_sid[sid] = name
    matches = {b: (metadata_by_sid.get(b[-3:]) == r['Japanese Name']) for b, r in block_to_row.items()}
    print('Metadata station-number and Japanese-name match:', sum(matches.values()), 'of', len(matches))

    records = list(csv.reader(Path('data/jma_station_discontinuities.csv').read_bytes()
                              .decode('shift_jis', errors='replace').splitlines()))
    h = records[0]
    temp_idx = [h.index(str(k)) for k in (5, 6, 7)]
    relocations = []
    wind_events = {b: [] for b in block_to_row}
    move_events = {b: [] for b in block_to_row}
    for r in records[3:]:
        if not r or r[0].strip() not in block_to_row:
            continue
        b = r[0].strip()
        try:
            year, month, day = int(r[1]), int(r[2]), int(r[3])
        except ValueError:
            continue
        if not 1953 <= year <= 2024:
            continue
        date = f'{year:04}-{month:02}-{day:02}'
        content = r[-1].strip()
        if r[4].strip() == '10':
            codes = [r[i].strip() for i in temp_idx]
            move_events[b].append((date, content, codes))
            relocations.append({'station': block_to_row[b]['Site Name'], 'block_no': b, 'station_no_3digit': b[-3:],
                                'event_date': date, 'jma_event_text': content, 'mean_temp_status_code': codes[0],
                                'max_temp_status_code': codes[1], 'min_temp_status_code': codes[2]})
        elif r[4].strip() == '11':
            wind_events[b].append(f'{date}: {content}')

    phen = pd.read_csv('data/station_year_phenology.csv')
    for e in relocations:
        e['mean_temp_status'] = CODE_MEANING.get(e['mean_temp_status_code'], 'Unmapped code')
        g = phen[(phen['Site Name'] == e['station']) & (phen['Year'] == int(e['event_date'][:4]))]
        if len(g):
            first = pd.to_datetime(g.iloc[0]['First_Bloom_Date'], errors='coerce')
            full = pd.to_datetime(g.iloc[0]['Full_Bloom_Date'], errors='coerce')
            event = pd.Timestamp(e['event_date'])
            e['first_bloom_date'] = first.date().isoformat() if pd.notna(first) else ''
            e['full_bloom_date'] = full.date().isoformat() if pd.notna(full) else ''
            if pd.notna(full) and event > full:
                rel = 'after_full_bloom'
            elif pd.notna(first) and event < first:
                rel = 'before_first_bloom'
            elif pd.notna(first) and pd.notna(full) and first <= event <= full:
                rel = 'between_bloom_stages'
            else:
                rel = 'date_comparison_unavailable'
            e['event_relative_to_bloom'] = rel
        else:
            e.update({'first_bloom_date': '', 'full_bloom_date': '', 'event_relative_to_bloom': 'no_phenology_row'})
        e['interpretation'] = ('Weather-station move; not sample-tree move. Apply JMA temperature-element '
                               'connection/correction status, and treat event-year exposure according to the date.')
    with Path('data/jma_weather_station_move_events.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(relocations[0]))
        w.writeheader()
        w.writerows(relocations)

    summary = []
    for r in idrows:
        b = r['Block_No']
        moves, winds = move_events[b], wind_events[b]
        event_text = '; '.join(f'{d}: {txt}' for d, txt, c in moves) if moves else 'No class-10 site relocation entry in 1953-2024'
        code_text = '; '.join(f'{d}: {"/".join(c)}' for d, txt, c in moves) if moves else 'No class-10 relocation to classify'
        summary.append({'station': r['Site Name'], 'jma_name': r['Japanese Name'], 'block_no': b,
                        'station_no_3digit': b[-3:], 'metadata_name_match': str(matches[b]).lower(),
                        'class10_site_relocations_1953_2024': event_text,
                        'mean_tmax_tmin_status_codes_at_relocations': code_text,
                        'class11_wind_instrument_moves_1953_2024': '; '.join(winds) if winds else 'None recorded in 1953-2024',
                        'source': SOURCE})
    with Path('data/jma_weather_station_history_summary.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    print('Move event rows:', len(relocations), 'station summary rows:', len(summary))
    for e in relocations:
        print(e['station'], e['event_date'], e['mean_temp_status_code'], e['event_relative_to_bloom'])


if __name__ == '__main__':
    main()
