// Queried by the gallery and exercised against the real manifest in Node.
export const categories = {
  all: 'All files', orientation: 'EXIF orientation', color: 'Color & alpha',
  size: 'File size', dimensions: 'Dimensions', filenames: 'Filenames', animation: 'Animation',
};

const aliases = {
  accents: 'unicode polish diacritics accents',
  rtl: 'unicode arabic right to left',
  emoji: 'unicode utf8',
  indexed: 'palette transparent alpha',
  transparent: 'transparency',
  'half-alpha': 'semi-transparent transparency',
  'duplicate-a': 'collision duplicate rabbit',
  'duplicate-b': 'collision duplicate tiger',
};

export const fileSize = n => n >= 1048575 ? n.toLocaleString('en-US') + ' B'
  : n >= 1024 ? (n / 1024).toFixed(1) + ' KiB' : n + ' B';

function normalize(text) {
  return text.toLowerCase().normalize('NFC')
    .replace(/(\d),(?=\d{3}\b)/g, '$1')
    .replace(/(\d)\s*[×x]\s*(\d)/g, '$1x$2')
    .replace(/(\d)\s*(mib|kib|bytes?|b)\b/g, '$1$2')
    .replace(/(\d)bytes?\b/g, '$1b')
    .replace(/exif[\s-]+(\d)\b/g, 'exif$1')
    .replace(/·/g, ' ').trim();
}

export function search(fixtures, { category = 'all', format = '', query = '' } = {}) {
  const words = normalize(query).split(/\s+/);
  const matches = fixtures.filter(file => {
    if (category !== 'all' && file.category !== category) return false;
    if (format && file.format !== format) return false;
    const text = normalize([file.id, file.title, categories[file.category], file.path,
      file.mode, file.format, file.mime, fileSize(file.bytes), aliases[file.id],
      file.check, file.expected].join(' '));
    return words.every(word => {
      if (/^\d+x\d+$/.test(word)) return word === file.width + 'x' + file.height;
      if (/^\d+b$/.test(word)) return word === file.bytes + 'b';
      if (/^\d+$/.test(word)) return [file.width, file.height, file.bytes, file.orientation].includes(Number(word))
        || text.match(/\d+/g)?.includes(word);
      return text.includes(word);
    });
  });
  if (category === 'orientation') matches.sort((a, b) => a.orientation - b.orientation);
  if (category === 'size') matches.sort((a, b) => a.bytes - b.bytes);
  return matches;
}
