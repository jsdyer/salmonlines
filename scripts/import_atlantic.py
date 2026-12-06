"""Reproduce the reviewed 2026 edition from DFO HTML files. No network during builds."""
from datetime import date
from html import unescape
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ASIR = 'https://inter-j02.dfo-mpo.gc.ca/asir/'
NL = 'https://www.nfl.dfo-mpo.gc.ca/en/atlantic-salmon-fishway-counts'
NOTES = [
    '', 'Fence operating since 2014.', 'Fence operating since 1993.', 'No 2014 data.',
    'No 2000 data.', 'Fence operating since 2017. No 2020 data.', 'Fence operating since 1987.',
    'Missing 2003–14.', 'Recent fence. DFO has no generation average.', '',
    'Fence operating since 2015.', 'Fence operating since 1986.',
    'The fence moved upstream to Gallants in 2022. Operations began in 2003, with 2020 missing and only part of 2021 counted.',
    'Fence operating since 1999.', 'Missing 1988–93, 1997–2001 and 2020.',
    'Fence operating since 2003. No 2010 data.', 'Fence operating since 2003.'
]


def graph(site, group):
    return f'{ASIR}report/graph?site={site}&countPeriod=1031&speciesType={group}'


def clean(s):
    return ' '.join(unescape(re.sub('<[^>]*>', '', s)).split())


def value(s):
    s = clean(s)
    if s == 'N/A':
        return None
    if re.fullmatch(r"[0-9]{1,3}(,[0-9]{3})+", s):
        s = s.replace(",", "")
    if not s.isdigit():
        raise ValueError(f'Unexpected count {s!r}')
    return int(s)


def extract(folder):
    def get(name, url):
        path = folder / name
        if not path.exists():
            with urlopen(Request(url, headers={'User-Agent': 'CoolCode Salmon Lines source review'}), timeout=60) as response:
                path.write_bytes(response.read())
        return path.read_text(encoding='utf-8')

    sites = {}
    for group in (1, 2):
        summary = get(f'as{group}', ASIR + f'report/count?countPeriod=1031&speciesType={group}')
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', summary, re.S):
            if 'scope="col" id="r' in row:
                river = clean(row)
            m = re.search(r'id="s(\d+)">.*?<a [^>]+>(.*?)<span', row, re.S)
            if not m:
                continue
            site = int(m[1])
            entry = sites.setdefault(site, dict(river=river, name=clean(m[2]), groups=[]))
            page = get(f'{site}-{group}', graph(site, group))
            label = 'salmon' if group == 1 else 'grilse'
            if f'Number of {label} by year' not in page or 'by October 31' not in page:
                raise ValueError(f'Review site {site} group {group}')
            series = {int(y): value(n) for y, n in re.findall(r'<th scope="row">(\d{4})</th>\s*<td>(.*?)</td>', page)}
            if list(series) != list(range(2011, 2027)):
                raise ValueError(f'Unexpected years at {site}')
            recent = {int(y): value(n) for y,n in re.findall(r'headers="y(\d{4}) [^"]+">(.*?)</td>', row)}
            if len(recent) != 4 or any(series[y] != n for y,n in recent.items()):
                raise ValueError(f'Check summary against annual table at {site}, {group}')
            entry['groups'].append(list(series.values()))
    html = get('asnl', NL)
    if 'September 6' not in html or '2026-09-09' not in html:
        raise ValueError('Review the new Newfoundland and Labrador edition and site notes')
    east = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', html, re.S):
        cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.S)
        if not cells or not clean(cells[0]).startswith('SFA '):
            continue
        label = clean(cells[0])
        area, name = clean(re.sub(r'<sup>.*?</sup>', '', cells[0])).split(' - ', 1)
        name = name.split('*')[0].strip()
        cutoff = label.split('*')[-1] if '*' in label else 'September 6'
        foot = re.search(r'<sup>([\d, ]+)', cells[0])
        note = NOTES[int(foot[1].split(',')[-1])] if foot else ''
        east.append(dict(area=area, name=name, cutoff=cutoff, note=note, counts=list(map(value, cells[1:]))))
    if len(sites) != 16 or len(east) != 20 or any(len(x['counts']) != 5 for x in east):
        raise ValueError('Review station coverage')
    return dict(maritime=sites, nl=east)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    data = dict(reviewed=date.fromisoformat(sys.argv[2]).isoformat(), **extract(folder))
    (ROOT / 'snapshot/atlantic-2026.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
