// Instala o bestiário como compêndios de mundo (sem módulo), enviando as artes ao servidor.
const { chromium } = require('playwright');
const fs = require('fs');
const R = require('path').resolve(__dirname, '..');
const DIR = 'eem-bestiario-ptbr';
const PA = 'bestiario-adversarios', PT = 'bestiario-tabelas';
const fix = (s) => typeof s === 'string' ? s.replaceAll('modules/eem-bestiario-ptbr/assets/', DIR + '/')
  .replaceAll('Compendium.eem-bestiario-ptbr.adversarios.', `Compendium.world.${PA}.`) : s;
const load = (d) => fs.readdirSync(d).map(f => JSON.parse(fs.readFileSync(d + '/' + f)));
const deep = (o) => JSON.parse(JSON.stringify(o, (k, v) => fix(v)));
const A = deep(load(R + '/packs/_source/adversarios')), T = deep(load(R + '/packs/_source/tabelas'));
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('https://guardioesdofoundry.duckdns.org/join', { waitUntil: 'networkidle' });
  await p.selectOption('#join-username', { label: 'Claude' }); await p.click('button[name=join]');
  await p.waitForFunction(() => window.game?.ready, null, { timeout: 120000 });
  await p.evaluate(async (DIR) => {
    const FP = foundry.applications.apps.FilePicker.implementation;
    for (const d of [DIR, DIR + '/art', DIR + '/tokens']) { try { await FP.createDirectory('data', d); } catch (e) {} }
  }, DIR);
  let n = 0;
  for (const sub of ['art', 'tokens']) {
    for (const f of fs.readdirSync(`${R}/assets/${sub}`)) {
      const b64 = fs.readFileSync(`${R}/assets/${sub}/${f}`).toString('base64');
      await p.evaluate(async ({ dir, f, b64 }) => {
        const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
        const file = new File([bin], f, { type: 'image/webp' });
        await foundry.applications.apps.FilePicker.implementation.upload('data', dir, file, {}, { notify: false });
      }, { dir: `${DIR}/${sub}`, f, b64 });
      n++;
    }
  }
  console.log('uploaded', n);
  const out = await p.evaluate(async ({ A, T, PA, PT }) => {
    const CC = foundry.documents.collections.CompendiumCollection;
    const mk = async (name, label, type) => game.packs.get('world.' + name) ?? CC.createCompendium({ name, label, type, packageType: 'world' });
    const pa = await mk(PA, 'Bestiário: Adversários', 'Actor');
    const pt = await mk(PT, 'Bestiário: Tabelas Aleatórias', 'RollTable');
    const strip = (d) => { d = foundry.utils.deepClone(d); delete d._key; delete d._stats; (d.results ?? []).forEach(r => { delete r._key; delete r._stats; }); return d; };
    const fa = A.filter(d => d._key.startsWith('!folders')).map(strip), da = A.filter(d => d._key.startsWith('!actors')).map(strip);
    const ft = T.filter(d => d._key.startsWith('!folders')).map(strip), dt = T.filter(d => d._key.startsWith('!tables')).map(strip);
    await Folder.createDocuments(fa, { pack: pa.collection, keepId: true });
    await Folder.createDocuments(ft, { pack: pt.collection, keepId: true });
    await Actor.createDocuments(da, { pack: pa.collection, keepId: true });
    await RollTable.createDocuments(dt, { pack: pt.collection, keepId: true });
    return [pa.collection, (await pa.getIndex()).size, pt.collection, (await pt.getIndex()).size];
  }, { A, T, PA, PT });
  console.log('packs', out);
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
