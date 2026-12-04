// Ordinary, locally generated archive; checks the interfaces consumed by pacote and node-gyp.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const tar = require('tar');
const pacote = require('pacote');
const { pipeline } = require('node:stream/promises');
const { createReadStream } = require('node:fs');
(async () => {
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(), 'cr-tar-'));
  try {
    const src = path.join(tmp, 'package');
    await fs.mkdir(src);
    await fs.writeFile(path.join(src, 'package.json'), JSON.stringify({ name: 'cr-tar-smoke', version: '1.0.0' }));
    const expected = 'teste de compatibilidade\n';
    await fs.writeFile(path.join(src, 'texto.txt'), expected);
    const archive = path.join(tmp, 'pacote.tgz');
    await tar.c({ cwd: tmp, gzip: true, file: archive }, ['package/package.json', 'package/texto.txt']);
    const dest = path.join(tmp, 'dest');
    await pacote.extract(archive, dest);
    assert.equal(await fs.readFile(path.join(dest, 'texto.txt'), 'utf8'), expected);
    console.log('tar.c + pacote.extract: OK');
    const out1 = path.join(tmp, 'file'), out2 = path.join(tmp, 'stream');
    await fs.mkdir(out1); await fs.mkdir(out2);
    await tar.extract({ file: archive, cwd: out1, strip: 1, filter: p => p.endsWith('texto.txt') });
    await pipeline(createReadStream(archive), tar.extract({ cwd: out2, strip: 1, filter: p => p.endsWith('texto.txt') }));
    assert.equal(await fs.readFile(path.join(out1, 'texto.txt'), 'utf8'), expected);
    assert.equal(await fs.readFile(path.join(out2, 'texto.txt'), 'utf8'), expected);
    console.log('tar.extract por arquivo e stream (interfaces de node-gyp): OK');
    console.log('tar', require('tar/package.json').version);
  } finally { await fs.rm(tmp, { recursive: true, force: true }); }
})().catch(e => { console.error(e); process.exitCode = 1; });
