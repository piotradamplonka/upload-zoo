// Run with npm test. Playwright sends real multipart requests over loopback.
import { test, expect } from '@playwright/test';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { once } from 'node:events';

const root = new URL('../docs/', import.meta.url);
const { fixtures } = JSON.parse(readFileSync(new URL('manifest.json', root), 'utf8'));
let server, endpoint;

test.beforeAll(async () => {
  // A local echo endpoint keeps the demo independent of a particular framework.
  server = createServer(async (req, res) => {
    try {
      const body = new Response(req, { headers: { 'content-type': req.headers['content-type'] } });
      const file = (await body.formData()).get('file');
      const sha256 = createHash('sha256').update(new Uint8Array(await file.arrayBuffer())).digest('hex');
      res.writeHead(file.size <= 1024 ** 2 ? 200 : 413, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ name: file.name, size: file.size, mime: file.type, sha256 }));
    } catch (error) {
      res.writeHead(400).end(String(error));
    }
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  endpoint = 'http://127.0.0.1:' + server.address().port + '/upload';
});

test.afterAll(async () => {
  if (server?.listening) await new Promise(resolve => server.close(resolve));
});

for (const fixture of fixtures) {
  test(fixture.id, async ({ request }) => {
    const name = fixture.path.split('/').at(-1);
    // Escape the path components, especially the literal # in the filename.
    const url = new URL(fixture.path.split('/').map(encodeURIComponent).join('/'), root);
    const response = await request.post(endpoint, {
      multipart: { file: { name, mimeType: fixture.mime, buffer: readFileSync(url) } },
    });
    expect(response.status()).toBe(fixture.id === 'above-1mib' ? 413 : 200);
    expect(await response.json()).toEqual({
      name, size: fixture.bytes, mime: fixture.mime, sha256: fixture.sha256,
    });
  });
}
