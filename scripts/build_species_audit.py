"""Which cherry taxon JMA observed at each station in each year (data/station_year_species_audit.csv).

JMA's bloom tables mark each station-year as a regular observation (Somei-yoshino) or a
substitute, but the annual code does not name the substitute. The name comes from JMA's
decade tables, whose last column lists each station's alternative species.

Steps (run in this order on 2026-11-26; this file restores that code):
  1. Match each Kaggle station to its JMA row by the first/full-bloom date sequence and
     decode the annual observation code (rm) for both stages.
  2. Kutchan: JMA's dated note gives Ezo-yamazakura through 1994 and Somei-yoshino in 1995-2006.
  3. Read the decade tables and assign each station-year a target taxon from the code and the
     station's listed alternative species. Target taxon is not the identity of the specimen tree.

Inputs: data/JMA-kaggle_dataest/sakura_{first,full}_bloom_dates.csv, data/jma_sakura_004.csv and
_005.csv (JMA first- and full-bloom tables, cp932), data/station_year_phenology.csv, and the eight
decade tables https://www.data.jma.go.jp/sakura/data/sakura003_00.html ... _07.html, saved in
data/raw/jma_sakura003/. If those pages are missing the script downloads them (8 small pages).
"""
import collections
import csv
import datetime
import os
import re
import urllib.request
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])

OUT = 'data/station_year_species_audit.csv'
DECADE_DIR = Path('data/raw/jma_sakura003')
DECADE_URL = 'https://www.data.jma.go.jp/sakura/data/sakura003_{:02d}.html'
TRANS = {'': 'Somei-yoshino',
         'えぞやまざくら': 'Ezo-yamazakura / Sargent cherry (Prunus sargentii)',
         'ちしまざくら': 'Chishima-zakura / Kurile cherry (Prunus nipponica var. kurilensis)',
         'ひかんざくら': 'Hikan-zakura / Taiwan cherry (Cerasus campanulata)'}


def rd(p, enc='utf-8-sig'):
    with open(p, encoding=enc, newline='') as f:
        return list(csv.reader(f))


def read_audit():
    with open(OUT, encoding='utf-8-sig', newline='') as f:
        r = csv.DictReader(f)
        return list(r.fieldnames), list(r)


def write_audit(fields, rows):
    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def decode(v):
    try:
        c = int(v)
    except ValueError:
        return 'no_observation', 'unknown'
    if c in (6, 7):
        return 'substitute', 'on_premises' if c == 6 else 'nearby'
    if c in (8, 9):
        return 'regular', 'on_premises' if c == 8 else 'nearby'
    if c in (3, 4):
        return 'quality_excluded', 'on_premises' if c == 3 else 'nearby'
    if c == 0:
        return 'no_observation', 'unknown'
    return 'unrecognized_code', 'unknown'


def step1_build():
    LF = [rd('data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv'), rd('data/JMA-kaggle_dataest/sakura_full_bloom_dates.csv')]
    JF = [rd('data/jma_sakura_004.csv', 'cp932'), rd('data/jma_sakura_005.csv', 'cp932')]
    local_sites = [x[0].strip() for x in LF[0][1:]]
    years = list(range(1953, 2026))

    def local_value(stage, i, year):
        v = LF[stage][i + 1][LF[stage][0].index(str(year))].strip()
        if not v or v in ('0', '-', '—'):
            return None
        return datetime.date.fromisoformat(v.split()[0]).strftime('%m%d')

    def jma_value(stage, j, year):
        v = JF[stage][j + 2][2 + 2 * (year - 1953)].strip()
        return str(int(v)).zfill(4) if v and v != '0' else None

    # Match stations by how many first/full dates agree exactly.
    lv = [[local_value(s, i, y) for s in range(2) for y in years] for i in range(102)]
    jv = [[jma_value(s, j, y) for s in range(2) for y in years] for j in range(102)]
    mapping = {}
    for i, site in enumerate(local_sites):
        scores = []
        for j in range(102):
            pairs = [(a, b) for a, b in zip(lv[i], jv[j]) if a is not None and b is not None]
            scores.append((sum(a == b for a, b in pairs), len(pairs), j))
        scores.sort(reverse=True)
        mapping[site] = (scores[0], scores[1])
    assert len({x[0][2] for x in mapping.values()}) == 102

    notes = {}
    with open('data/JMA-kaggle_dataest/sakura_first_bloom_dates.csv', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            notes[r['Site Name'].strip()] = (r.get('Notes') or '').strip()
    with open('data/station_year_phenology.csv', encoding='utf-8-sig', newline='') as f:
        phen = list(csv.DictReader(f))

    fields = ['Site Name', 'Year', 'JMA_Station_Number', 'JMA_Japanese_Name', 'Mapping_Method', 'Mapping_Exact_Matches',
              'Mapping_Overlap', 'Species_Source_Note', 'Species_Assumption', 'Annual_Source_Taxon_Label',
              'Annual_Source_Taxon_Confidence', 'First_Bloom_Date_Local', 'First_Bloom_JMA_MMDD', 'First_Bloom_rm',
              'First_Bloom_Target_Class', 'First_Bloom_Observation_Location', 'Full_Bloom_Date_Local',
              'Full_Bloom_JMA_MMDD', 'Full_Bloom_rm', 'Full_Bloom_Target_Class', 'Full_Bloom_Observation_Location',
              'First_Full_Target_Status_Agreement', 'Code_Interpretation_Caveat']
    for s in ['First_Bloom', 'Full_Bloom']:
        fields.extend([s + '_Species_Group_Assessment', s + '_Candidate_Taxon', s + '_Candidate_Taxon_Evidence'])

    rowsout = []
    for p in phen:
        site = p['Site Name'].strip()
        y = int(p['Year'])
        score, second = mapping[site]
        j = score[2]
        first, full = JF[0][j + 2], JF[1][j + 2]
        q = 2 + 2 * (y - 1953)
        fd, fr = first[q].strip(), first[q + 1].strip()
        ud, ur = full[q].strip(), full[q + 1].strip()
        ft, fl = decode(fr)
        ut, ul = decode(ur)
        note = notes.get(site, '')
        annual_label = ''
        confidence = 'not_available_from_station_note'
        if site == 'Kutchan' and note:
            if y <= 1994:
                annual_label = 'Sargent cherry (Kaggle note; historical interval)'
                confidence = 'station_note_with_year_interval'
            elif 1995 <= y <= 2006:
                annual_label = 'Yoshino Cherry (Kaggle wording; cultivar normalization unresolved)'
                confidence = 'station_note_with_year_interval'
            else:
                confidence = 'no_annual_taxon_statement_for_year'
        elif note:
            confidence = 'undated_station_level_note_only'
        agreement = ('agree' if ft == ut and ft in ('regular', 'substitute') else
                     ('disagree' if ft in ('regular', 'substitute') and ut in ('regular', 'substitute') else 'not_comparable'))
        caveat = ('rm=6/7: substitute; rm=8/9: regular; rm=3/4: excluded from statistical use; rm=0: no observation. '
                  'rm does not name substitute taxon.')
        if y <= 1987:
            caveat += ' Before 1988 some nearby observations are coded as on-premises.'
        outrow = {'Site Name': site, 'Year': y, 'JMA_Station_Number': first[0].strip(),
                  'JMA_Japanese_Name': first[1].strip(), 'Mapping_Method': 'exact first/full date-sequence fingerprint',
                  'Mapping_Exact_Matches': score[0], 'Mapping_Overlap': score[1], 'Species_Source_Note': note,
                  'Species_Assumption': p.get('Species_Assumption', ''), 'Annual_Source_Taxon_Label': annual_label,
                  'Annual_Source_Taxon_Confidence': confidence, 'First_Bloom_Date_Local': p['First_Bloom_Date'],
                  'First_Bloom_JMA_MMDD': fd, 'First_Bloom_rm': fr, 'First_Bloom_Target_Class': ft,
                  'First_Bloom_Observation_Location': fl, 'Full_Bloom_Date_Local': p['Full_Bloom_Date'],
                  'Full_Bloom_JMA_MMDD': ud, 'Full_Bloom_rm': ur, 'Full_Bloom_Target_Class': ut,
                  'Full_Bloom_Observation_Location': ul, 'First_Full_Target_Status_Agreement': agreement,
                  'Code_Interpretation_Caveat': caveat}
        for stage, cls in [('First_Bloom', ft), ('Full_Bloom', ut)]:
            candidate = assessment = evidence = ''
            if cls == 'regular':
                assessment = 'JMA regular target; national default is Somei-yoshino, exact specimen not confirmed by rm'
                if site == 'Kutchan' and 1995 <= y <= 2006:
                    candidate = 'Yoshino Cherry (Kaggle wording; exact cultivar unresolved)'
                    evidence = 'year-bounded station note and regular rm status agree'
                elif site == 'Iwamizawa' and 'Sargent cherry' in note and y <= 1980:
                    assessment = 'JMA regular status conflicts with undated Sargent-cherry station note; exact annual taxon unresolved'
                    evidence = 'annual rm status and undated station note disagree in category; do not assign taxon'
                elif not note:
                    candidate = 'Somei-yoshino (JMA default inference; exact specimen not named in rm code)'
                    evidence = 'JMA regular rm status plus JMA general target guidance'
                else:
                    candidate = 'Somei-yoshino (JMA default inference; source note also retained)'
                    evidence = 'JMA regular rm status plus JMA general target guidance; source note is not annual'
            elif cls == 'substitute':
                assessment = 'JMA substitute target; exact taxon assessed from source note only'
                if site == 'Kutchan' and y <= 1994:
                    candidate = 'Sargent cherry / Ezo-yamazakura (Prunus sargentii)'
                    evidence = 'year-bounded Kaggle station note and substitute rm status agree'
                elif 'Sargent cherry' in note:
                    candidate = 'Sargent cherry / Ezo-yamazakura (Prunus sargentii)'
                    evidence = 'undated station-level note candidate; annual identity not independently documented'
                elif 'Taiwan cherry' in note:
                    candidate = 'Taiwan cherry / Kanhizakura-Hikan-zakura (Cerasus campanulata)'
                    evidence = 'undated station-level note candidate; annual identity not independently documented'
                elif 'Kurile Island' in note:
                    candidate = 'Kurile cherry (Prunus nipponica var. kurilensis)'
                    evidence = 'undated station-level note candidate; annual identity not independently documented'
                else:
                    assessment = 'JMA substitute target; exact substitute taxon unresolved'
                    evidence = 'rm status does not encode taxon'
            elif cls == 'quality_excluded':
                assessment = 'JMA observation is marked quality-excluded'
                evidence = 'JMA format guide says Sakura flowering rm=3/4 are not used in statistics'
            else:
                assessment = 'No classifiable JMA annual target status'
                evidence = 'No JMA date/status code for this stage-year'
            outrow[stage + '_Species_Group_Assessment'] = assessment
            outrow[stage + '_Candidate_Taxon'] = candidate
            outrow[stage + '_Candidate_Taxon_Evidence'] = evidence
        rowsout.append(outrow)
    write_audit(fields, rowsout)
    print('step 1: rows', len(rowsout), 'mapping exact/overlap', sum(x[0][0] for x in mapping.values()),
          sum(x[0][1] for x in mapping.values()))


def step2_kutchan():
    fields, rows = read_audit()
    for r in rows:
        if r['Site Name'] != 'Kutchan':
            continue
        y = int(r['Year'])
        for stage in ('First_Bloom', 'Full_Bloom'):
            cls = r[stage + '_Target_Class']
            if y <= 1994 and cls == 'substitute':
                r[stage + '_Candidate_Taxon'] = 'Ezo-yamazakura/Sargent cherry (Prunus sargentii; JMA historical note)'
                r[stage + '_Candidate_Taxon_Evidence'] = 'JMA historical note specifies Ezo-yamazakura through 1994; annual rm is substitute-coded'
            elif 1995 <= y <= 2006 and cls == 'regular':
                r[stage + '_Candidate_Taxon'] = 'Somei-yoshino (JMA historical note, 1995–2006)'
                r[stage + '_Candidate_Taxon_Evidence'] = 'JMA historical note specifies Somei-yoshino during 1995–2006; annual rm is regular-coded'
        if y <= 2006:
            r['Annual_Source_Taxon_Confidence'] = 'official_JMA_and_Kaggle_year_bounded_note'
    write_audit(fields, rows)


def decade_alternatives(names):
    """Station (Japanese name) -> alternative species named in the last column of JMA's decade tables."""
    DECADE_DIR.mkdir(parents=True, exist_ok=True)
    for k in range(8):
        fn = DECADE_DIR / f'sakura003_{k:02d}.html'
        if not fn.exists():
            print('downloading', DECADE_URL.format(k))
            urllib.request.urlretrieve(DECADE_URL.format(k), fn)
    alt_maps = []
    for fn in sorted(DECADE_DIR.glob('sakura003_*.html')):
        pre = re.search(r'<pre>(.*?)</pre>', fn.read_text(encoding='utf-8'), re.S).group(1)
        m = {}
        for line in pre.splitlines():
            line = line.strip()
            for name in names:
                if line.startswith(name):
                    hit = re.search(r'(えぞやまざくら|ちしまざくら|ひかんざくら)\s*$', line[len(name):].strip())
                    m[name] = hit.group(1) if hit else ''
                    break
        assert len(m) == 102, (fn, len(m))
        alt_maps.append(m)
    assert all(x == alt_maps[0] for x in alt_maps), 'decade tables disagree on alternative species'
    return alt_maps[0]


def step3_assign_taxa():
    fields, rows = read_audit()
    names = sorted({x['JMA_Japanese_Name'] for x in rows}, key=len, reverse=True)
    alt = decade_alternatives(names)
    newfields = fields + ['JMA_Decadal_Alternative_Species', 'First_Bloom_Assigned_Target_Taxon',
                          'Full_Bloom_Assigned_Target_Taxon', 'Taxon_Assignment_Evidence']
    for x in rows:
        jname = x['JMA_Japanese_Name']
        raw = alt[jname]
        x['JMA_Decadal_Alternative_Species'] = TRANS[raw]

        def assign(code):
            year = int(x['Year'])
            if code in ('', '0'):
                return 'No annual observation'
            # JMA dates Kutchan's change explicitly, overriding the table's blank column.
            if jname == '倶知安' and year <= 1994:
                return TRANS['えぞやまざくら']
            if jname == '倶知安' and 1995 <= year <= 2006:
                return 'Somei-yoshino'
            if code in ('6', '7', '3', '4'):
                return TRANS[raw] if raw else 'Substitute taxon unresolved (JMA table blank)'
            if code in ('8', '9'):
                return 'Somei-yoshino'
            return 'Unresolved'

        x['First_Bloom_Assigned_Target_Taxon'] = assign(x['First_Bloom_rm'])
        x['Full_Bloom_Assigned_Target_Taxon'] = assign(x['Full_Bloom_rm'])
        x['Taxon_Assignment_Evidence'] = ('Official JMA decade table alternative-species column + annual rm target class; '
                                          'Kutchan dated JMA note overrides blank/default column (Ezo through 1994; '
                                          'Somei-yoshino 1995-2006). Target taxon is not specimen-tree identity.')
    for x in rows:
        for stage in ('First_Bloom', 'Full_Bloom'):
            val = x[stage + '_Assigned_Target_Taxon']
            if val == 'No annual observation':
                continue
            x[stage + '_Candidate_Taxon'] = val
            x[stage + '_Candidate_Taxon_Evidence'] = x['Taxon_Assignment_Evidence']
            x[stage + '_Species_Group_Assessment'] = 'JMA annual target taxon assigned from official decade alternative + annual rm status'
    write_audit(newfields, rows)
    for k in ['First_Bloom_Assigned_Target_Taxon', 'Full_Bloom_Assigned_Target_Taxon']:
        print(k, dict(collections.Counter(x[k] for x in rows)))


if __name__ == '__main__':
    step1_build()
    step2_kutchan()
    step3_assign_taxa()
    print('wrote', OUT)
