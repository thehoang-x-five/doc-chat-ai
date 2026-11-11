import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
import { legacyFiles, readLegacy } from './legacy-baseline.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const current = path.join(root, 'src');
const methods = source => new Set([...source.matchAll(/apiClient\.([\w]+)\s*\(/g)].map(match => match[1]));
const routes = legacyFiles().filter(file => /^routes\/[^/]+\.tsx$/.test(file)).map(file => path.basename(file));
let checked = 0;
for (const file of routes.filter(file => file.endsWith('.tsx'))) {
  const before = await readLegacy(`routes/${file}`);
  // Legacy analytics routes redirect; existing personal practice lives in Learning.
  const relocatedRoute = file === 'Settings.tsx' ? 'components/settings/AccountSettings.tsx' : file === 'MemoryManagement.tsx' ? 'components/memori/MemorySidebar.tsx' : `routes/${['Dashboard.tsx', 'Analytics.tsx'].includes(file) ? 'Learning.tsx' : file}`;
  const after = await readFile(path.join(current, relocatedRoute), 'utf8');
  const actual = methods(after);
  for (const method of methods(before)) {
    if (['Analytics.tsx', 'Dashboard.tsx'].includes(file) && ['getWorkspaceOverview', 'getDocuments', 'getConversationsPage', 'getMemoryStats', 'getWorkspaces', 'listStudyTransformationRuns'].includes(method)) {
      // 04/11: Learning Progress intentionally no longer presents operational statistics.
      assert((await readFile(path.join(current, 'lib/api.ts'), 'utf8')).includes(`async ${method}(`), `Existing API compatibility removed: ${method}`);
      assert(!actual.has(method), `Operational query restored to Learning Progress: ${method}`);
    } else if (file === 'Chat.tsx' && method === 'createWorkspace') {
      assert((await readFile(path.join(current, 'components/workspace/EmptyWorkspace.tsx'), 'utf8')).includes('CreateWorkspaceDialog'));
      assert(methods(await readFile(path.join(current, 'components/layout/WorkspaceDialogs.tsx'), 'utf8')).has(method));
    } else if (file === 'Chat.tsx' && method === 'getCategories') {
      assert(methods(await readFile(path.join(current, 'components/workspace/SourceLibrary.tsx'), 'utf8')).has(method), 'Category management belongs in Sources, never a hidden Chat filter');
    } else if (file === 'KnowledgeBase.tsx') {
      const relocated = ['components/workspace/SourceLibrary.tsx', 'components/workspace/ReaderPane.tsx', 'components/workspace/WorkspaceContext.tsx'];
      const relocatedActions = new Set((await Promise.all(relocated.map(file => readFile(path.join(current, file), 'utf8')))).flatMap(source => [...methods(source)]));
      assert(relocatedActions.has(method), `Relocated Knowledge action missing: ${method}`);
      assert(after.includes('<Navigate') && after.includes("params.set('materials', '1')"), 'Old Knowledge URL must redirect to the Sources shelf');
    } else if (file === 'Chat.tsx' && method === 'getDocuments') {
      assert(methods(await readFile(path.join(current, 'components/workspace/WorkspaceContext.tsx'), 'utf8')).has(method), 'Source documents must be loaded by the scoped workspace provider');
    } else if (file === 'Chat.tsx' && ['togglePinConversation', 'toggleArchiveConversation', 'updateConversationNote'].includes(method)) {
      assert(methods(await readFile(path.join(current, 'lib/hooks/useConversationActions.ts'), 'utf8')).has(method), `Relocated conversation action missing: ${method}`);
    } else if (file === 'MemoryManagement.tsx' && method === 'getWorkspaces') {
      assert(methods(await readFile(path.join(current, 'components/workspace/WorkspaceContext.tsx'), 'utf8')).has(method), 'Membership validation must remain in workspace provider');
    } else assert(actual.has(method), `${file}: original API action missing: ${method}`);
  }
  checked++;
}
const app = await readFile(path.join(root, 'src/App.tsx'), 'utf8');
const oldApp = await readLegacy('App.tsx');
for (const match of oldApp.matchAll(/<Route path="([^"]+)"/g)) assert(app.includes(`path="${match[1]}"`), `Route missing: ${match[1]}`);
function actions(source) {
  const ast = ts.createSourceFile('Transformations.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  let result = [];
  function walk(node) {
    if (ts.isTypeAliasDeclaration(node) && node.name.text === 'TransformationId') result = node.type.types.map(type => type.literal.text);
    ts.forEachChild(node, walk);
  }
  walk(ast);
  return result;
}
const beforeActions = actions(await readLegacy('routes/Transformations.tsx'));
assert.equal(beforeActions.length, 16);
const taskCatalog = await readFile(path.join(current, 'lib/studyTaskCatalog.ts'), 'utf8');
assert.deepEqual(actions(taskCatalog), beforeActions);
for (const file of ['routes/Transformations.tsx', 'components/notebook/NoteStudyTasks.tsx']) {
  const source = await readFile(path.join(current, file), 'utf8');
  assert(source.includes("from '@/lib/studyTaskCatalog'"), `${file}: task templates must use the shared catalog`);
}
// Presentation may change without changing event handlers or domain expressions.
function withoutStaticClasses(source) {
  const ast = ts.createSourceFile('view.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  assert.equal(ast.parseDiagnostics.length, 0, 'Cannot compare an invalid TSX view');
  const ranges = [];
  function walk(node) {
    if (ts.isJsxAttribute(node) && node.name.getText(ast) === 'className' && node.initializer && ts.isStringLiteral(node.initializer)) {
      ranges.push([node.initializer.getStart(ast), node.initializer.end]);
    }
    ts.forEachChild(node, walk);
  }
  walk(ast);
  for (const [start, end] of ranges.sort((a, b) => b[0] - a[0])) source = source.slice(0, start) + '"presentation"' + source.slice(end);
  return source;
}
// The FE intentionally thins focus decoration; all other source remains comparable.
function withThinFocus(source) {
  return source.replace(/\r\n/g, '\n').replace(/(focus(?:-visible|-within)?:)ring-2(?![\w-])/g, '$1ring-1')
    .replace(/(focus(?:-visible|-within)?:)ring-offset-2(?![\w-])/g, '$1ring-offset-0');
}
assert.equal(withoutStaticClasses('<button className="old" onClick={save} />'), withoutStaticClasses('<button className="new" onClick={save} />'));
assert.notEqual(withoutStaticClasses('<button className="old" onClick={save} />'), withoutStaticClasses('<button className="new" onClick={remove} />'));
assert.equal(withThinFocus('focus-visible:ring-2 focus:ring-offset-2 border-2'), 'focus-visible:ring-1 focus:ring-offset-0 border-2');
assert.notEqual(withThinFocus('onClick={save} focus:ring-2'), withThinFocus('onClick={remove} focus:ring-1'));
const aiBefore = await readLegacy('routes/AIConfig.tsx');
const aiAfter = await readFile(path.join(current, 'routes/AIConfig.tsx'), 'utf8');
// Settings now owns presentation. Preserve every AI state/effect/handler before
// the loading/render branch, rather than requiring the retired three-column JSX.
function aiController(source) {
  const ast = ts.createSourceFile('AIConfig.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  assert.equal(ast.parseDiagnostics.length, 0);
  const controller = ast.statements.find(node => ts.isFunctionDeclaration(node) && node.name?.text === 'AIConfig');
  const printer = ts.createPrinter({ removeComments: true });
  const boundary = controller.body.statements.findIndex(node => ts.isIfStatement(node) && node.expression.getText(ast) === 'isLoading');
  assert(boundary > 0, 'Missing AI loading boundary');
  return controller.body.statements.slice(0, boundary).map(node => printer.printNode(ts.EmitHint.Unspecified, node, ast)).join('\n');
}
assert.equal(aiController(aiAfter), aiController(aiBefore), 'AI state/effects/mutations/OAuth/cache controller changed');
function aiInteractions(source) {
  const ast = ts.createSourceFile('AIConfig.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const printer = ts.createPrinter({ removeComments: true });
  const handlers = [];
  function visit(node) {
    if (ts.isJsxAttribute(node) && /^(onClick|onChange|onConfirm|onCancel|onSave|onTest|onDelete|onEdit|onRemove|onRefresh|onSetDefault|onRevokeSharing|onViewQuota|onKeyInput|onAddKey|onRemoveKey|onAccountId|disabled|value|type)$/.test(node.name.getText(ast))) handlers.push(printer.printNode(ts.EmitHint.Unspecified, node, ast));
    ts.forEachChild(node, visit);
  }
  visit(ast); return handlers;
}
const newInteractions = aiInteractions(aiAfter);
for (const handler of aiInteractions(aiBefore)) {
  if (handler === 'onClick={onClose}') {
    assert(aiAfter.includes('<Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>'), 'Quota dialog close must remain wired');
  } else assert(newInteractions.includes(handler), `AI interaction removed: ${handler}`);
}
assert.notEqual(aiController(aiAfter.replace('await apiClient.saveApiKey', 'await apiClient.deleteApiKey')), aiController(aiBefore), 'Controller guard must detect changed mutations');
// The review's optional instance ID prevents duplicate IDs in retained Learning tabs.
function withoutReviewInstanceId(source) {
  return source.replace(/\r\n/g, '\n').replace('  panelId?: string;\n', '').replace("  panelId = 'learning-review',\n", '')
    .replace('id={panelId} data-learning-review', 'id="learning-review"');
}
assert.notEqual(withoutReviewInstanceId('onClick={save}'), withoutReviewInstanceId('onClick={remove}'));
assert.equal(withThinFocus('onClick={save}\r\n'), withThinFocus('onClick={save}\n'));
assert.equal(withoutReviewInstanceId('  panelId?: string;\r\n'), '');
for (const file of ['components/study/LearningReviewPanel.tsx', 'routes/Users.tsx']) {
  const after = await readFile(path.join(current, file), 'utf8');
  assert.equal(withThinFocus(file.endsWith('LearningReviewPanel.tsx') ? withoutReviewInstanceId(after) : after), withThinFocus(await readLegacy(file)), `Preserved business view changed: ${file}`);
}
function rendererBehavior(source) {
  const ast = ts.createSourceFile('renderer.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const handlers = [];
  const printer = ts.createPrinter({ removeComments: true });
  const result = ts.transform(ast, [context => {
    function visit(node) {
      if (ts.isImportDeclaration(node) && !node.importClause && node.moduleSpecifier.text.endsWith('.css')) return undefined;
      if (ts.isJsxElement(node) || ts.isJsxSelfClosingElement(node) || ts.isJsxFragment(node)) {
        function events(child) {
          if (ts.isJsxAttribute(child) && /^(on[A-Z]|value$|checked$|disabled$|min$|max$|step$|tabIndex$)/.test(child.name.getText(ast))) handlers.push(printer.printNode(ts.EmitHint.Unspecified, child, ast));
          ts.forEachChild(child, events);
        }
        events(node);
        return ts.factory.createIdentifier('__presentation');
      }
      // Only the requested initial visibility is allowed to differ from the old renderer.
      if (ts.isVariableDeclaration(node) && node.name.getText(ast) === '[panelOpen, setPanelOpen]' && node.initializer && ts.isCallExpression(node.initializer)) {
        return ts.factory.updateVariableDeclaration(node, node.name, node.exclamationToken, node.type,
          ts.factory.updateCallExpression(node.initializer, node.initializer.expression, node.initializer.typeArguments, [ts.factory.createFalse()]));
      }
      return ts.visitEachChild(node, visit, context);
    }
    return node => ts.visitNode(node, visit);
  }]);
  const code = printer.printFile(result.transformed[0]);
  result.dispose();
  return { code, handlers };
}
assert.notDeepEqual(rendererBehavior('function View(){return <button onClick={save}/>;}'), rendererBehavior('function View(){return <button onClick={remove}/>;}'));
const rendererPath = 'components/study/ArtifactViewer.tsx';
assert.deepEqual(rendererBehavior(await readFile(path.join(current, rendererPath), 'utf8')), rendererBehavior(await readLegacy(rendererPath)), 'Renderer non-JSX logic or interactive handlers changed beyond the allowed default panel visibility');
for (const destination of ['<Notebook', '<Learning active={isLearning}', '<LegacyStudyRedirect', '<LegacyMemoryRedirect', '<StudyDock']) assert(app.includes(destination), `Relocated surface missing: ${destination}`);
assert(app.includes('path="/learning/*"') && app.includes('path="/analytics"'));
const analyticsRedirect = await readFile(path.join(current, 'routes/Analytics.tsx'), 'utf8');
assert(analyticsRedirect.includes('/learning${search}${hash}'), 'Legacy learning links must retain quiz/deck/artifact/workspace parameters and hash');
const settings = await readFile(path.join(current, 'routes/Settings.tsx'), 'utf8');
assert(settings.includes('<AIConfig section=') && settings.includes('<WorkspaceSettings'), 'Personal AI/workspaces belong inside Settings');
assert(!app.includes('requireRole="admin"') && !app.includes('<Users'), 'Retired admin UI must not be mounted');
assert(app.includes('<Navigate to="/settings?section=models" replace />') && app.includes('<Navigate to="/settings?section=workspaces" replace />'), 'Retired settings URLs need compatible personal destinations');
const workspaceSettings = await readFile(path.join(current, 'components/settings/WorkspaceSettings.tsx'), 'utf8');
for (const action of ['getWorkspaces', 'createWorkspace', 'updateWorkspace', 'deleteWorkspace']) assert(methods(workspaceSettings).has(action), `Personal workspace action missing: ${action}`);
assert(![...methods(workspaceSettings)].some(method => /Admin/.test(method)), 'Personal workspace UI must not call cross-account admin APIs');
const settingsShell = await readFile(path.join(current, 'components/workspace/WorkspaceShell.tsx'), 'utf8');
assert(!settingsShell.includes('data-account-role') && !settingsShell.includes('to="/users"'), 'Retired global-role UI restored');
assert(!settings.includes('<MemoryPreferences') && !settings.includes('value="memory"') && settings.includes('/chat?memory=1'));
const memoryPanel = await readFile(path.join(current, 'components/memori/MemorySidebar.tsx'), 'utf8');
for (const method of ['listFacts', 'recallFacts', 'getKnowledgeGraph', 'getMemoryStats', 'addFacts', 'pinFact', 'updateFactImportance', 'deleteFact', 'deleteFacts', 'listPendingMemoryFacts', 'approvePendingMemoryFact', 'rejectPendingMemoryFact']) assert(methods(memoryPanel).has(method), `Relocated memory action missing: ${method}`);
assert(!memoryPanel.includes('memoryFilter') && memoryPanel.includes("memoryType: 'memory'"), 'Long-term memory must not restore study-note tabs');
const notebook = await readFile(path.join(current, 'routes/Notebook.tsx'), 'utf8');
assert(notebook.includes('<NotebookNotes') && !notebook.includes('surface="library"') && !notebook.includes('<Tabs'));
assert(notebook.includes('studyChatUrl'), 'Old products bookmark must still open Studio, not lose results');
const notes = await readFile(path.join(current, 'components/notebook/NotebookNotes.tsx'), 'utf8');
for (const method of ['listFacts', 'addFacts', 'updateFactContent', 'pinFact', 'deleteFacts']) assert(methods(notes).has(method), `Notebook action missing: ${method}`);
assert(!methods(notes).has('updateFactImportance') && !notes.includes('data-note-source') && !notes.includes('note-page-properties'), 'Notebook must not restore the removed properties or source-view UI');
assert(notes.includes('data-note-page-menu'), 'Notebook page actions belong in the overflow menu');
assert(notes.includes("memoryType: 'study'"));
const notebookPanel = await readFile(path.join(current, 'components/notebook/NotebookSidebar.tsx'), 'utf8');
for (const method of ['listFacts', 'recallFacts', 'addFacts']) assert(methods(notebookPanel).has(method), `Chat notebook action missing: ${method}`);
assert(notebookPanel.includes("memoryType: 'study'") && notebookPanel.includes("sourceType: 'study_note'") && notebookPanel.includes('<NotePageEditor'), 'Chat notebook must use the real editor and study-note persistence');
assert(!notebookPanel.includes("memoryType: 'memory'") && !notebookPanel.includes('updateFactImportance'), 'Chat notebook must remain separate from long-term memory');
console.log(JSON.stringify({ status: 'PASS', routes_with_preserved_api_actions: checked, study_types: beforeActions.length, scope: 'Structural source parity only, not full behavior or live generation acceptance.' }, null, 2));
