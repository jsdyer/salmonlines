const panel = document.querySelector('#survey-strips');
const slider = panel.querySelector('#survey-year');
const rows = new Map(JSON.parse(panel.querySelector('#survey-data').textContent).map(row => [row[0], row]));
const lanes = [...panel.querySelectorAll('.survey-strip')];
const first = Number(slider.min), last = Number(slider.max);
const format = new Intl.NumberFormat('en-CA', {maximumFractionDigits: 3});

function display(year) {
  const row = rows.get(year);
  slider.value = year;
  const link = panel.querySelector('#inspect-explorer');
  if (link) {
    link.href = link.dataset.series + '&year=' + year;
    link.textContent = 'Open ' + year + ' in the explorer';
  }
  panel.querySelector('#survey-read-year').textContent = year;
  panel.querySelector('#survey-read-info').textContent = row
    ? 'Adult presence: ' + row[5] + ' · Enumeration method: ' + row[6]
    : 'No survey row in the DFO record for this analysis year.';
  const spoken = [];
  lanes.forEach((lane, index) => {
    const value = row?.[index + 1];
    const reading = !row ? 'No row' : value === null ? 'No estimate' : format.format(value);
    lane.querySelector('.strip-value').textContent = reading;
    lane.querySelector('.strip-cursor').setAttribute('transform', 'translate(' + ((year - first) * 10 + 5) + ' 0)');
    spoken.push(lane.querySelector('strong').textContent + ', ' + reading);
  });
  slider.setAttribute('aria-valuetext', year + '. ' + spoken.join('. '));
}

function saveYear() {
  const url = new URL(location.href);
  url.searchParams.set('year', slider.value);
  url.hash = 'survey-strips';
  history.replaceState(null, '', url);
}

for(const lane of lanes) {
  const strip = lane.querySelector('svg');
  strip.addEventListener('click', event => {
    const box = strip.getBoundingClientRect();
    const index = Math.floor((event.clientX - box.left) / box.width * (1 + last - first));
    display(Math.max(first, Math.min(last, first + index)));
    saveYear();
  });
}
slider.addEventListener('input', () => display(Number(slider.value)));
slider.addEventListener('change', saveYear);
const requested = new URL(location.href).searchParams.get('year');
const valid = /^\d{4}$/.test(requested) && Number(requested) >= first && Number(requested) <= last;
display(valid ? Number(requested) : last);
panel.querySelector('.strips-control').hidden = false;
