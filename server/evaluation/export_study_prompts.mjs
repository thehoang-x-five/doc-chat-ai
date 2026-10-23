// Parse static UI configuration; never execute the TSX application to extract prompts.
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import ts from '../../frontend/node_modules/typescript/lib/typescript.js';

const options = new Map();
for (let index = 2; index < process.argv.length; index += 2) {
  options.set(process.argv[index], process.argv[index + 1]);
}
if (!options.get('--output')) throw new Error('Provide --output for a new prompt snapshot');
const sourcePath = path.resolve('frontend/src/routes/Transformations.tsx');
const source = await readFile(sourcePath, 'utf8');
const tree = ts.createSourceFile(sourcePath, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
const arrays = new Map();
function visit(node) {
  if (ts.isVariableDeclaration(node) && ts.isIdentifier(node.name)
      && node.initializer && ts.isArrayLiteralExpression(node.initializer)) {
    arrays.set(node.name.text, node.initializer.elements);
  }
  ts.forEachChild(node, visit);
}
visit(tree);
function fields(node) {
  if (!ts.isObjectLiteralExpression(node)) throw new Error('Expected a static configuration object');
  return new Map(node.properties.filter(ts.isPropertyAssignment).map(property => [
    property.name.getText(tree).replace(/^['"]|['"]$/g, ''), property.initializer,
  ]));
}
function literal(node) {
  if (!node || !ts.isStringLiteral(node)) throw new Error('Expected a literal prompt/id');
  return node.text;
}
const standard = (arrays.get('summaryLevels') || []).map(fields)
  .find(row => literal(row.get('id')) === 'standard');
if (!standard) throw new Error('Missing standard summary prompt');
const instructions = {};
for (const row of (arrays.get('transformations') || []).map(fields)) {
  const id = literal(row.get('id'));
  if (instructions[id]) throw new Error('Duplicate task ID');
  instructions[id] = id === 'summary' ? literal(standard.get('prompt')) : literal(row.get('defaultPrompt'));
}
if (Object.keys(instructions).length !== 16) throw new Error('Expected all sixteen UI tasks');
const result = {
  schema_version: 'study-ui-prompts:v1', language: 'vi', source: 'frontend/src/routes/Transformations.tsx',
  source_sha256: createHash('sha256').update(source).digest('hex'), instructions,
  scope: 'Vietnamese static UI defaults; counts/options remain runner request fields',
};
const output = path.resolve(options.get('--output'));
await mkdir(path.dirname(output), { recursive: true });
await writeFile(output, JSON.stringify(result, null, 2) + '\n', { encoding: 'utf8', flag: 'wx' });
console.log(`Exported ${Object.keys(instructions).length} UI prompts to ${output}`);
