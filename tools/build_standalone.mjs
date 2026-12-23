// Builds last-exit-standalone.html: index.html with the four models embedded.
// The models are stored without Draco so the page needs no decoder download and also
// runs in sandboxed previews.   npm install && npm run standalone
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import draco3d from 'draco3dgltf';

const root = fileURLToPath(new URL('..', import.meta.url));
const models = { player: 'player_car', police: 'police_car', props: 'city_props', realms: 'realms' };
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() });

const parts = [];
for (const [key, file] of Object.entries(models)) {
  const doc = await io.read(`${root}models/${file}.glb`);
  for (const ext of doc.getRoot().listExtensionsUsed()) if (/draco/.test(ext.extensionName)) ext.dispose();
  parts.push(`${key}:"${Buffer.from(await io.writeBinary(doc)).toString('base64')}"`);
}
const html = await readFile(`${root}index.html`, 'utf8');
if (!html.includes('<!--EMBED-->')) throw new Error('index.html has no <!--EMBED--> marker');
await writeFile(`${root}last-exit-standalone.html`, html.replace('<!--EMBED-->', () => `<script>window.EMBEDDED_MODELS={${parts.join(',')}}</script>`));
console.log('Wrote last-exit-standalone.html');
