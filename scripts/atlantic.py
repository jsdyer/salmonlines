"""Render a dated Atlantic edition independently of Pacific population estimates."""
import csv
from html import escape
import json
from pathlib import Path
import re

from import_atlantic import ASIR, NL, graph

LABELS = ('Salmon ≥63 cm', 'Grilse <63 cm')


def fmt(n):
    return 'No count' if n is None else f'{n:,}'


def bar(n, peak, kind=''):
    width = 100 * (n or 0) / max(1, peak)
    return (f'<span class="fish-bar {kind}"><b>{fmt(n)}</b>'
            f'<span aria-hidden="true"><i style="width:{width:.4f}%"></i></span></span>')


def panel(key, region, name, summary, body, opened=False):
    return (f'<details class="station" id="{key}" data-region="{region}"{" open" if opened else ""}>'
            f'<summary><strong>{escape(name)}</strong><span>{escape(summary)}</span></summary>'
            f'{body}<p><a href="#{key}">Link to this station</a> · <a href="#choose">Choose another</a></p></details>')


def maritime(site, entry, rows):
    region = 'Nova Scotia' if int(site) >= 15 else 'New Brunswick'
    name = entry['name']
    river = entry['river']
    if not name.startswith(river):
        name = river + ' · ' + name
    groups = entry['groups']
    peak = max((n for group in groups for n in group if n is not None), default=0)
    years = []
    blocks = []
    for i in reversed(range(16)):
        year = 2011 + i
        a, b = (group[i] for group in groups)
        if a is not None or b is not None:
            years.append(year)
        for k, n in enumerate((a, b), 1):
            rows.append([region, name, 'October 31', year, LABELS[k-1], n, graph(site, k)])
        blocks.append(f'<div class="fish-year"><strong>{year}</strong>{bar(a,peak)}{bar(b,peak,"small-fish")}</div>')
    body = ('<div class="fish-year fish-key"><b>Year</b><b>Salmon ≥63 cm</b><b>Grilse &lt;63 cm</b></div>'
            + ''.join(blocks)) if years else '<p>DFO lists this station but gives no October 31 values in either size group for 2011–2026.</p>'
    body += (f'<p>DFO annual tables · <a href="{escape(graph(site,1))}">Salmon</a> · '
             f'<a href="{escape(graph(site,2))}">Grilse</a></p>')
    summary = 'No published October counts' if not years else (
        f'{years[0]} · Salmon {fmt(groups[0][years[0]-2011])} · Grilse {fmt(groups[1][years[0]-2011])}')
    return panel('site-'+site, region, name, region + ' · ' + summary, body, site == '15')


def northern(entry, rows):
    region = 'Labrador' if entry['area'] in ('SFA 1', 'SFA 2') else 'Newfoundland'
    name = entry['name']
    cutoff = entry['cutoff']
    values = entry['counts']
    generation = '2019–25' if region == 'Labrador' else '2020–25'
    labels = ['2026', generation+' mean', '1992–2025 mean', '1984–91 mean', '2025']
    peak = max(n for n in values if n is not None)
    change = values[0] - values[-1]
    key = re.sub('[^a-z0-9]+','-',name.lower()).strip('-')
    body = f'<p>{escape(entry["area"])} · Each comparison runs through {cutoff}. {escape(entry["note"])}</p>'
    for i in (0,4,1,2,3):
        rows.append([region,name,cutoff,labels[i],'Site total',values[i],NL])
        body += (f'<div class="fish-total"><strong>{labels[i]}</strong>'
                 + bar(values[i],peak,'mean' if i in (1,2,3) else '')+'</div>')
    summary = f'{region} · {cutoff} · {values[0]:,} in 2026 ({change:+,} since 2025)'
    return panel(key,region,name,summary,body,name.startswith('Exploits River'))


def publish(stage, app, write_page):
    data = json.loads((Path(__file__).resolve().parents[1]/'snapshot/atlantic-2026.json').read_text())
    rows = []
    sites = data['maritime']
    maritime_html = ''.join(maritime(i,sites[i],rows) for i in ['15','16',*[str(n) for n in range(1,15)]])
    nl_html = ''.join(northern(entry,rows) for entry in data['nl'])
    body = f'''
    <p class="coast-note">A trapnet samples passing fish. A fence or fishway counts fish at a particular crossing.
    Operating dates, interruptions and methods vary. Compare years at one station. Adding stations can count the same fish twice.
    The <a href="../">Pacific explorer</a> uses separate population estimates.</p>
    <div id="choose"><p>Open <a href="#site-15">Sackville River</a> near Halifax,
    <a href="#site-6">the Miramichi</a>, <a href="#exploits-river-bishop-s-falls">Exploits River</a>
    or <a href="#sandhill-river">Sandhill River</a>.</p>
    <div id="station-filters" hidden><label>Find a river or station<input id="river-name" type="search" placeholder="Try LaHave or a dam"></label>
    <label>Area<select id="region"><option value="">All areas</option><option>Nova Scotia</option><option>New Brunswick</option>
    <option>Newfoundland</option><option>Labrador</option></select></label><button id="reset-sites" type="button">Clear</button>
    <span role="status" id="matched"></span></div></div>
    <p><a href="./counts.csv" download>Download all station counts (CSV)</a> · Reviewed {escape(data['reviewed'])}.
    This is a fixed 2026 edition. DFO may revise counts. A blank CSV cell or “No count” means unavailable. A printed zero means DFO reported zero.</p>
    <section class="coast"><h2>Nova Scotia and New Brunswick</h2>
    <p>Open a station for annual counts through October 31, from 2011 to 2026. The summary shows the last year with a value.
    DFO divides Atlantic salmon by length from the snout to the fork of the tail. Both bars use the same scale within each station.</p>
    <p><a href="{ASIR}">DFO Atlantic Salmon Index Rivers and counting methods</a></p>{maritime_html}</section>
    <section class="coast"><h2>Newfoundland and Labrador</h2>
    <p>DFO reports one combined count per site here. Open a river to compare 2026 with 2025 and historical averages through the same calendar date.
    Each chart starts at zero and scales to that site. The previous generation covers 2020–25 on the island and 2019–25 in Labrador.
    Some years are missing from the averages.</p>
    <p><a href="{NL}">DFO fence and fishway counts and site notes</a> · Last seasonal report, September 9, 2026.
    DFO labels the counts preliminary. They run through September 6 or the earlier date shown.</p>{nl_html}</section>
    <script type="module" src="../atlantic.mjs"></script>'''
    url = write_page(stage,'atlantic','Atlantic salmon counts by river',
                     'Explore 36 monitoring sites across Nova Scotia, New Brunswick, Newfoundland and Labrador. See how many Atlantic salmon passed a station and how the count changed.',
                     body,[(app,'Salmon Lines · Pacific estimates'),(app+'series/','Pacific profiles')],app)
    with (stage/'atlantic/counts.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['area','station','through','year_or_average','measure','fish','source'])
        writer.writerows(rows)
    return url
