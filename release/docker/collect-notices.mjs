import fs from 'node:fs';
import path from 'node:path';

const sections = [];
const seen = new Set();
function scan(modules) {
  if (!fs.existsSync(modules)) return;
  const entries = fs.readdirSync(modules, {withFileTypes: true});
  for (const entry of entries) {
    if (entry.name.startsWith('.')) continue;
    const dir = path.join(modules, entry.name);
    if (!entry.isDirectory()) continue;
    if (entry.name.startsWith('@')) {
      scan(dir);
      continue;
    }
    const manifest = path.join(dir, 'package.json');
    if (fs.existsSync(manifest)) {
      const pkg = JSON.parse(fs.readFileSync(manifest, 'utf8'));
      const key = pkg.name + '@' + pkg.version;
      if (!seen.has(key)) {
        seen.add(key);
        const files = fs.readdirSync(dir).filter(n => /^(licen[cs]e|notice|copying)([._-].*)?$/i.test(n)).sort();
        const texts = files.filter(n => fs.statSync(path.join(dir,n)).isFile())
          .map(n => '--- ' + n + ' ---\n' + fs.readFileSync(path.join(dir,n),'utf8'));
        if (!texts.length) {
          const readme = fs.readdirSync(dir).find(n => /^readme(?:[._-].*)?$/i.test(n));
          if (readme && fs.statSync(path.join(dir,readme)).isFile()) {
            const content = fs.readFileSync(path.join(dir,readme),'utf8');
            const heading = /^(?:#{1,6}\s*)?Licen[cs]e(?:\s|\(|$).*$/im.exec(content);
            if (heading) texts.push('--- ' + readme + ' license section ---\n' + content.slice(heading.index));
          }
        }
        sections.push([key, 'Declared license: ' + JSON.stringify(pkg.license ?? 'unspecified'),
          ...(texts.length ? texts : ['No license or notice file found in package.'])].join('\n'));
      }
    }
    scan(path.join(dir, 'node_modules'));
  }
}
scan('node_modules');
fs.writeFileSync('third-party-notices.txt',
  'CivicLens release build dependency notices\nIncludes build-time dependencies. Upstream terms apply.\n\n' +
  sections.sort().join('\n\n' + '='.repeat(60) + '\n\n') + '\n');
console.log('Collected notices for ' + sections.length + ' packages.');
