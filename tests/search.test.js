import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { search, fileSize } from '../docs/search.js';

const { fixtures } = JSON.parse(readFileSync(new URL('../docs/manifest.json', import.meta.url)));
const ids = (query, options) => search(fixtures, { query, ...options }).map(f => f.id);

test('dimensions and bytes are exact, including formatted labels', () => {
  for (const q of ['1x1', '1 × 1', '1 X 1']) assert.deepEqual(ids(q), ['one-pixel']);
  for (const q of ['1,048,576', '1048576', '1,048,576 B', '1048576 bytes']) {
    assert.deepEqual(ids(q), ['exact-1mib']);
  }
  assert.deepEqual(ids('1 × 10,000'), ['tall']);
  for (const file of fixtures) {
    assert.ok(ids(file.width + ' × ' + file.height + ' · ' + fileSize(file.bytes)).includes(file.id));
  }
});

test('common aliases and exact EXIF tag searches', () => {
  assert.deepEqual(ids('Arabic'), ['rtl']);
  assert.equal(ids('Unicode').length, 3);
  assert.deepEqual(ids('EXIF 6'), ['exif-6']);
  assert.deepEqual(ids('avatar.png'), ['duplicate-a', 'duplicate-b']);
  assert.deepEqual(ids('żółw-łąka.png'.normalize('NFD')), ['accents']);
});

test('search combines with category and format filters', () => {
  assert.deepEqual(ids('1 MiB', { category: 'size' }), ['below-1mib', 'exact-1mib', 'above-1mib']);
  assert.deepEqual(ids('', { format: 'PNG', category: 'orientation' }), []);
  assert.deepEqual(ids('', { category: 'orientation' }), Array.from({ length: 8 }, (_, i) => 'exif-' + (i + 1)));
});
