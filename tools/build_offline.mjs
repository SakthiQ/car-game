// Builds car-game-offline.html: one file with the game, Three.js, the font and the models inside.
// It needs no internet and no server. The models are stored without Draco so no decoder is needed.
//   npm install && npm run offline
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import draco3d from 'draco3dgltf';
import { build } from 'esbuild';

const root = fileURLToPath(new URL('..', import.meta.url));
const models = { player: 'player_car', police: 'police_car', harbor: 'police_harbor', scrap: 'police_scrap', metro: 'police_metro', props: 'city_props', realms: 'realms' };
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() });

const parts = [];
for (const [key, file] of Object.entries(models)) {
  const doc = await io.read(`${root}models/${file}.glb`);
  for (const ext of doc.getRoot().listExtensionsUsed()) if (/draco/.test(ext.extensionName)) ext.dispose();
  parts.push(`${key}:"${Buffer.from(await io.writeBinary(doc)).toString('base64')}"`);
}
const swap = (text, from, to) => { if (text.split(from).length !== 2) throw new Error(`Expected exactly one ${from}`); return text.replace(from, () => to); };
let html = await readFile(`${root}index.html`, 'utf8');
html = swap(html, '<!--EMBED-->', `<script>window.EMBEDDED_MODELS={${parts.join(',')}}</script>`);
html = html.replace(/\n\s*<a class="offline"[\s\S]*?<\/a>/, '');      // no need to offer the download inside the download

// the font, from the same family the live page loads
let css = '';
for (const [weight, style] of [[500, 'normal'], [600, 'normal'], [700, 'normal'], [700, 'italic'], [800, 'italic']]) {
  const data = (await readFile(`${root}node_modules/@fontsource/barlow-condensed/files/barlow-condensed-latin-${weight}-${style}.woff2`)).toString('base64');
  css += `@font-face{font-family:"Barlow Condensed";font-style:${style};font-weight:${weight};src:url(data:font/woff2;base64,${data}) format("woff2")}`;
}
html = html.replace(/<link [^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\n?/g, '').replace('</title>', () => `</title>\n<style>${css}</style>`);

// the game code with Three.js bundled in
const open = '<script type="module">', a = html.indexOf(open), b = html.indexOf('</script>', a);
if (a < 0) throw new Error('index.html has no module script');
const out = await build({ stdin: { contents: html.slice(a + open.length, b), resolveDir: root, loader: 'js' }, bundle: true, format: 'esm', minify: true, legalComments: 'eof', write: false, alias: { 'three/addons': 'three/examples/jsm' } });
html = html.slice(0, a) + open + out.outputFiles[0].text.replace(/<\/script/gi, '<\\/script') + html.slice(b);
html = html.replace(/<script type="importmap">[\s\S]*?<\/script>\n?/, '');
await writeFile(`${root}car-game-offline.html`, html);
console.log(`Wrote car-game-offline.html, ${(html.length / 1048576).toFixed(1)} MB`);
