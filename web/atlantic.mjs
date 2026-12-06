const sites = [...document.querySelectorAll('.station')];
const query = document.querySelector('#river-name');
const region = document.querySelector('#region');
const normalize = text => text.toLowerCase().replace(/[^a-z0-9]+/g, '');
function filter() {
  const term = normalize(query.value);
  let count = 0;
  for (const site of sites) {
    site.hidden = Boolean((region.value && region.value !== site.dataset.region) ||
      !normalize(site.querySelector('summary').textContent).includes(term));
    if (!site.hidden) count++;
  }
  for (const section of document.querySelectorAll('.coast')) {
    section.hidden = !section.querySelector('.station:not([hidden])');
  }
  document.querySelector('#matched').textContent = count ? count + ' of ' + sites.length + ' sites' : 'No matching sites. Try a shorter name or clear the filters.';
}
function clear() {
  query.value = region.value = '';
  filter();
}
function reveal() {
  const site = document.getElementById(location.hash.slice(1));
  if (!site?.matches('.station')) return;
  if (site.hidden) clear();
  site.open = true;
  site.scrollIntoView({block:'start'});
}
query.addEventListener('input',filter);
region.addEventListener('change',filter);
document.querySelector('#reset-sites').addEventListener('click',clear);
document.querySelector('#station-filters').hidden = false;
window.addEventListener('hashchange',reveal);
document.addEventListener('click',event => {
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash) reveal();
});
filter();
reveal();
