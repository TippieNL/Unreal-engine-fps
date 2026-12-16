// Validates every .glb under <Generated>/meshes and <Generated>/preview with the Khronos glTF validator.
// Usage: node validate.mjs [GeneratedDir]   (exit code 1 if any file has errors)
import fs from 'node:fs';
import path from 'node:path';
import validator from 'gltf-validator';

const root = path.resolve(process.argv[2] ?? '../../Generated');
const files = ['meshes', 'preview']
  .map((d) => path.join(root, d))
  .filter((d) => fs.existsSync(d))
  .flatMap((d) => fs.readdirSync(d).filter((f) => f.endsWith('.glb')).map((f) => path.join(d, f)));

let errors = 0, warnings = 0;
for (const file of files) {
  const report = await validator.validateBytes(new Uint8Array(fs.readFileSync(file)), { maxIssues: 50 });
  const { numErrors, numWarnings, messages } = report.issues;
  errors += numErrors; warnings += numWarnings;
  if (numErrors || numWarnings) {
    console.log(`${path.relative(root, file)}: ${numErrors} errors, ${numWarnings} warnings`);
    for (const m of messages.slice(0, 5)) console.log(`   [${m.severity}] ${m.code}: ${m.message} @ ${m.pointer ?? ''}`);
  }
}
console.log(`Validated ${files.length} files: ${errors} errors, ${warnings} warnings`);
process.exit(errors ? 1 : 0);
