// Only needed if Blender's exporter reported "Draco is not available" (the pip build of bpy).
//   npm install
//   node tools/compress_draco.mjs models/*.glb
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRDracoMeshCompression } from '@gltf-transform/extensions';
import { weld } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.encoder': await draco3d.createEncoderModule(),
  'draco3d.decoder': await draco3d.createDecoderModule(),
});
for (const file of process.argv.slice(2)) {
  const doc = await io.read(file);
  await doc.transform(weld());
  doc.createExtension(KHRDracoMeshCompression).setRequired(true).setEncoderOptions({
    method: KHRDracoMeshCompression.EncoderMethod.EDGEBREAKER,
    encodeSpeed: 4, decodeSpeed: 5,
    quantizationBits: { POSITION: 14, NORMAL: 10, TEX_COORD: 12 },
  });
  await io.write(file, doc);
  console.log('Draco compressed', file);
}
