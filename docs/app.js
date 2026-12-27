const $ = selector => document.querySelector(selector);
const categories = {
  all: 'All files', orientation: 'EXIF orientation', color: 'Color & alpha',
  size: 'File size', dimensions: 'Dimensions', filenames: 'Filenames', animation: 'Animation',
};
let cases = [];
let category = 'all';
const dialog = $('dialog');
const query = $('#query');
const format = $('#format');
const grid = $('#grid');

const fileURL = file => new URL(file.path.split('/').map(encodeURIComponent).join('/'), location.href).href;
const fileSize = n => n >= 1048575 ? n.toLocaleString('en-US') + ' B'
  : n >= 1024 ? (n / 1024).toFixed(1) + ' KiB' : n + ' B';
const dimensions = (width, height) => width + ' × ' + height;
const filterButtons = () => document.querySelectorAll('.filters button');

function setupArt(box, file) {
  box.className = 'art';
  if (['indexed', 'transparent', 'half-alpha'].includes(file.id)) box.classList.add('alpha');
  if (['tall', 'wide'].includes(file.id)) box.classList.add(file.id);
  if (file.id === 'panorama') box.classList.add('contain');
  const img = box.querySelector('img');
  img.src = file.preview;
}

function download(link, file) {
  link.href = fileURL(file);
  link.download = file.path.split('/').at(-1);
  link.setAttribute('aria-label', 'Download ' + file.title);
  link.title = 'Download ' + link.download;
}

function card(file) {
  const item = $('#card').content.firstElementChild.cloneNode(true);
  setupArt(item.querySelector('.art'), file);
  const title = item.querySelector('h3 a');
  title.textContent = file.title;
  title.href = '#' + file.id;
  item.querySelector('.badge').textContent = file.format;
  item.querySelector('.meta').textContent = dimensions(file.width, file.height) + ' · ' + fileSize(file.bytes);
  download(item.querySelector('.save'), file);
  return item;
}

function render() {
  const words = query.value.trim().toLowerCase().split(/\s+/);
  const matches = cases.filter(file => {
    if (category !== 'all' && file.category !== category) return false;
    if (format.value && file.format !== format.value) return false;
    const text = [file.id, file.title, categories[file.category], file.path, file.mode,
      file.format, file.mime, file.width + 'x' + file.height, file.bytes,
      file.check, file.expected].join(' ').toLowerCase();
    return words.every(word => text.includes(word));
  });
  for (const button of filterButtons()) button.setAttribute('aria-pressed', category === button.dataset.category);
  if (category === 'orientation') matches.sort((a, b) => a.orientation - b.orientation);
  if (category === 'size') matches.sort((a, b) => a.bytes - b.bytes);
  grid.replaceChildren(...matches.map(card));
  $('#count').textContent = matches.length;
  $('.empty').hidden = matches.length > 0;
}

function preview(file) {
  const art = $('dialog .art');
  const toggle = $('#toggle');
  const note = $('#note');
  setupArt(art, file);
  const img = art.querySelector('img');
  img.alt = file.title + ' preview';
  toggle.hidden = !file.orientation && file.frames === 1;
  let alternate = false;
  function show() {
    art.classList.toggle('portrait', Boolean(alternate && file.orientation >= 5));
    if (file.orientation) {
      toggle.textContent = alternate ? 'Show expected result' : 'Show stored pixels';
      img.src = alternate ? file.storedPreview : file.preview;
      note.textContent = alternate ? 'Before applying EXIF orientation' : 'After applying EXIF orientation';
    } else if (file.frames > 1) {
      toggle.textContent = alternate ? 'Stop animation' : 'Play animation';
      img.src = alternate ? fileURL(file) : file.preview;
      note.textContent = file.frames + ' frames · ' + file.frameDurationMs + ' ms each · infinite loop';
    } else {
      note.textContent = ['tall', 'wide'].includes(file.id) ? 'Short side enlarged for visibility.'
        : file.id === 'one-pixel' ? 'One pixel enlarged for visibility.' : '';
    }
  }
  toggle.onclick = () => { alternate = !alternate; show(); };
  show();
}

function showCase() {
  const file = cases.find(f => f.id === location.hash.slice(1));
  if (!file) {
    if (dialog.open) dialog.close();
    return;
  }
  $('dialog .badge').textContent = file.format + ' / ' + categories[file.category];
  $('#case-name').textContent = file.title;
  $('#filename').textContent = file.path.split('/').at(-1);
  $('#check').textContent = file.check;
  $('#expected').textContent = file.expected;
  const facts = {
    'Stored dimensions': dimensions(file.width, file.height),
    'Display dimensions': dimensions(file.displayWidth, file.displayHeight),
    'Color mode': file.mode,
    'File size': file.bytes.toLocaleString('en-US') + ' bytes',
  };
  $('dl').replaceChildren();
  for (const [label, value] of Object.entries(facts)) {
    const term = document.createElement('dt');
    const data = document.createElement('dd');
    term.textContent = label;
    data.textContent = value;
    $('dl').append(term, data);
  }
  preview(file);
  download($('dialog .save'), file);
  $('#copy-url').onclick = () => copy($('#copy-url'), fileURL(file));
  $('details').open = false;
  $('#json').textContent = JSON.stringify(file, null, 2);
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}

const timers = new WeakMap();
async function copy(button, text) {
  try {
    await navigator.clipboard.writeText(text);
    const label = button.lastChild;
    button.dataset.label ||= label.textContent;
    label.textContent = 'Copied!';
    clearTimeout(timers.get(button));
    timers.set(button, setTimeout(() => { label.textContent = button.dataset.label; }, 1600));
  } catch {
    window.prompt('Copy this text', text);
  }
}

$('#dismiss').onclick = () => dialog.close();
dialog.addEventListener('click', event => {
  const rect = dialog.getBoundingClientRect();
  if (event.target === dialog && (event.clientX < rect.left || event.clientX > rect.right
    || event.clientY < rect.top || event.clientY > rect.bottom)) dialog.close();
});
dialog.addEventListener('close', () => {
  $('dialog .art img').removeAttribute('src');
  if (cases.some(f => '#' + f.id === location.hash)) {
    history.replaceState(null, '', location.pathname + location.search);
  }
});
window.addEventListener('hashchange', showCase);
document.addEventListener('keydown', event => {
  if (event.key === '/' && !dialog.open && event.target !== query && !event.ctrlKey && !event.metaKey) {
    event.preventDefault();
    query.focus();
  }
});

const snippets = {
  shell: '# Point this at your local upload endpoint\ncurl -F "file=@fixtures/size/exact-1mib.png" \\\n  http://localhost:3000/upload',
  js: "// Inside a Playwright test with your upload page open\nawait page.locator('input[type=file]').setInputFiles(\n  'fixtures/orientation/exif-6.jpg'\n);",
  py: "# Requires Pillow\nfrom PIL import Image, ImageOps\n\nwith Image.open('fixtures/orientation/exif-6.jpg') as img:\n    assert img.size == (320, 480)\n    assert ImageOps.exif_transpose(img).size == (480, 320)",
};
$('#sample').textContent = snippets.shell;
for (const tab of document.querySelectorAll('[data-lang]')) {
  tab.onclick = () => {
    $('[data-lang][aria-pressed="true"]').setAttribute('aria-pressed', false);
    tab.setAttribute('aria-pressed', true);
    $('#sample').textContent = snippets[tab.dataset.lang];
  };
}
$('#copy-code').onclick = () => copy($('#copy-code'), $('#sample').textContent);

async function start() {
  const response = await fetch('manifest.json');
  if (!response.ok) throw new Error('Manifest unavailable');
  cases = (await response.json()).fixtures;
  for (const [key, title] of Object.entries(categories)) {
    const button = document.createElement('button');
    button.dataset.category = key;
    button.textContent = title;
    button.onclick = () => { category = key; render(); };
    $('.filters').append(button);
  }
  query.oninput = format.onchange = render;
  $('#reset').onclick = () => {
    query.value = format.value = '';
    category = 'all';
    render();
    query.focus();
  };
  render();
  showCase();
}

start().catch(error => {
  console.error(error);
  grid.textContent = 'Could not load the gallery. Reload the page or use the ZIP above.';
});
