import assert from 'node:assert/strict';
import test from 'node:test';
import katex from 'katex';

test('math renderer keeps supported formulas renderable', () => {
  for (const formula of ['x^2 + y^2 = z^2', String.raw`\theta_j := \theta_j - \alpha \frac{\partial J}{\partial \theta_j}`,
    String.raw`\begin{pmatrix}1 & 2 \\ 3 & 4\end{pmatrix}`]) {
    const html = katex.renderToString(formula, { throwOnError: true });
    assert.match(html, /class="katex"/);
    assert.match(html, /<math/);
  }
});

test('inherited trust cannot enable attacker-supplied links', () => {
  const options = Object.assign(Object.create({ trust: true }), { throwOnError: false, strict: 'ignore' });
  const html = katex.renderToString(String.raw`\href{https://example.com/untrusted}{click}`, options);
  assert.doesNotMatch(html, /href="https:\/\/example\.com\/untrusted"/);
});

test('untrusted math cannot embed external images', () => {
  const html = katex.renderToString(String.raw`\includegraphics{https://example.com/untrusted.png}`, {
    throwOnError: false, strict: 'ignore', trust: false,
  });
  assert.doesNotMatch(html, /<img\b/);
});
