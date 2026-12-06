"""Render four aligned survey measures from one NuSEDS population and waterbody."""
from html import escape
from itertools import groupby
import json


def plot(values, maximum, key):
    # Ten SVG units per calendar year keeps the hit area and the chart in step.
    width = 10 * len(values)
    bars, zeros, blanks, absent = [], [], [], []
    for index, value in enumerate(values):
        x = index * 10
        if value == 0:
            zeros.append(f'M{x + 1} 45h8')
        elif isinstance(value, (int, float)):
            height = 40 * value / maximum
            bars.append(f'M{x + 1} 41v-{height:.4f}h8V41z')
    for status, columns in groupby(enumerate(values), key=lambda point: point[1] if point[1] in ('absent', None) else 'value'):
        if status == 'value':
            continue
        block = list(columns)
        start = block[0][0] * 10
        path = f'M{start} 0h{len(block) * 10}v48H{start}z'
        (blanks if status is None else absent).append(path)
    empty = f'<path fill="url(#blank-{key})" d="{"".join(blanks)}"/>' if blanks else ''
    empty += f'<path fill="url(#absent-{key})" d="{"".join(absent)}"/>' if absent else ''
    return f'''<svg viewBox="0 0 {width} 48" preserveAspectRatio="none" aria-hidden="true" focusable="false">
<defs><pattern id="blank-{key}" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M-1 1l2-2m-1 8l7-7m-1 8l2-2" class="blank-stroke"/></pattern>
<pattern id="absent-{key}" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" class="absent-dot"/></pattern></defs>
{empty}<path d="M0 41H{width}" class="strip-base"/><path class="strip-bars" d="{"".join(bars)}"/><path class="strip-zeros" d="{"".join(zeros)}"/>
<path class="strip-cursor" d="M0 0v48" transform="translate({width-5} 0)"/></svg>'''


def survey_strips(rows, measures, source, name, format_number, *, interactive=True, explorer_url=None, measure=None):
    first, last = rows[0][0], rows[-1][0]
    by_year = {row[0]: row for row in rows}
    maximum = max((v for row in rows for v in row[1:5] if v is not None), default=0)
    lanes = []
    for pos, (key, label, _) in enumerate(measures, start=1):
        values = [by_year[y][pos] if y in by_year else 'absent' for y in range(first, last + 1)]
        lanes.append(f'''<div class="survey-strip strip-{key}">
<div class="strip-label"><strong>{escape(label)}</strong><span class="strip-value">{format_number(rows[-1][pos])}</span></div>
{plot(values, maximum, key)}</div>''')

    samples = [[*row[:5], source['presence'][row[5]].capitalize() or 'Unreported',
                source['methods'][row[6]] or 'Unreported'] for row in rows]
    payload = json.dumps(samples, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    action = (f'<p class="year-action"><a id="inspect-explorer" data-series="{escape(explorer_url)}" '
              f'href="{escape(explorer_url)}&amp;year={last}">Open {last} in the explorer</a> '
              f'· {escape(measure)}</p>') if explorer_url else ''
    scripts = (f'<script type="application/json" id="survey-data">{payload}</script>'
               '<script type="module" src="../../survey-strips.mjs"></script>') if interactive else ''
    return f'''<section id="survey-strips" aria-labelledby="strips-title">
<p class="strips-place">{escape(name)}</p><div class="strips-heading"><h2 id="strips-title">Spawning estimates across measures</h2>
<p class="strips-span">{first}–{last}</p></div>
<p class="strips-hint">Compare the four DFO measures on one scale. Each column is one analysis year.</p>
<p class="strips-scale">Scale for all rows <strong>0–{format_number(maximum)} fish</strong></p>
<div class="survey-lanes">{''.join(lanes)}</div>
<div class="strips-axis" aria-hidden="true"><span>{first}</span><span>{(first+last)//2}</span><span>{last}</span></div>
<div class="strips-control" hidden><label for="survey-year">Inspect a year</label><input type="range" id="survey-year" min="{first}" max="{last}" value="{last}" step="1"></div>
<div class="strips-reading"><strong id="survey-read-year">{last}</strong><span id="survey-read-info">Adult presence: {escape(samples[-1][5])} · Enumeration method: {escape(samples[-1][6])}</span></div>
{action}<ul class="strips-legend" aria-label="Chart symbols"><li class="zero-key">Reported zero</li><li class="blank-key">Blank estimate</li><li class="absent-key">No survey row</li></ul>
<p class="strips-foot">Estimates can overlap across measures. Read each row separately. Methods and survey effort can change between years.</p>
{scripts}</section>'''
