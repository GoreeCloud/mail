// Builds the web app into `dist`: a few files with names that change whenever they do. SPDX-License-Identifier: Apache-2.0
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';

const here = new URL('.', import.meta.url).pathname, out = `${here}dist`, brand = `${here}../brand/`, version = JSON.parse(readFileSync(`${here}package.json`, 'utf8')).version;
// Only what makes messages safe, for `tests/web.py` to throw rubbish at.
if (process.argv[2] === '--only-clean') { await build({ absWorkingDir: here, entryPoints: ['src/clean.ts'], bundle: true, format: 'iife', globalName: 'mail', outfile: process.argv[3], logLevel: 'warning' }); process.exit(); }
rmSync(out, { recursive: true, force: true });
mkdirSync(`${out}/a`, { recursive: true });
await build({ absWorkingDir: here, entryPoints: { app: 'src/main.tsx', style: 'src/style.css' }, bundle: true, minify: true, format: 'esm', target: ['chrome120', 'firefox128', 'safari17.4'], jsx: 'automatic', outdir: `${out}/a`, entryNames: '[name]-[hash]', assetNames: '[name]-[hash]', loader: { '.woff2': 'file' }, define: { 'process.env.NODE_ENV': '"production"', VERSION: JSON.stringify(version) }, legalComments: 'linked', logLevel: 'warning', preserveSymlinks: true });
for (const n of ['favicon.svg', 'icon-32.png', 'icon-192.png', 'icon-512.png']) cpSync(`${brand}${n}`, `${out}/a/${n}`);

writeFileSync(`${out}/a/fonts-license.txt`, ['Inter', 'JetBrains-Mono'].map((f) => readFileSync(`${here}fonts/LICENSE-${f}.txt`, 'utf8')).join('\n\n'));

const files = () => readdirSync(`${out}/a`).sort(), find = (p) => files().find((f) => p.test(f));
writeFileSync(`${out}/manifest.webmanifest`, `${JSON.stringify({ id: '/', name: 'GoreeCloud Mail', short_name: 'Mail', description: 'Mail that gets to the point.', lang: 'en', start_url: '/inbox', scope: '/', display: 'standalone', background_color: '#14205A', theme_color: '#F5F7FC', categories: ['productivity'], icons: [{ src: '/a/favicon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' }, ...[192, 512].map((s) => ({ src: `/a/icon-${s}.png`, sizes: `${s}x${s}`, type: 'image/png', purpose: 'any' }))], shortcuts: [{ name: 'Codes', url: '/codes' }, { name: 'Search', url: '/search' }] }, null, 1)}\n`);
writeFileSync(`${out}/index.html`, readFileSync(`${here}src/index.html`, 'utf8').replace('SCRIPT', find(/^app-.*\.js$/)).replace('STYLE', find(/^style-.*\.css$/)).replace('INTER', find(/^inter-latin-wght.*woff2$/)));
const kept = ['/', '/manifest.webmanifest', ...files().filter((f) => !/\.txt$/.test(f)).map((f) => `/a/${f}`)], sum = createHash('sha256');
for (const f of kept) sum.update(f).update(readFileSync(`${out}${f === '/' ? '/index.html' : f}`));
writeFileSync(`${out}/sw.js`, readFileSync(`${here}src/sw.js`, 'utf8').replace('BUILD', sum.digest('hex').slice(0, 16)).replace('LIST', JSON.stringify(kept)));
console.log(`built ${version}: ${files().length} files, ${Math.round(files().reduce((n, f) => n + readFileSync(`${out}/a/${f}`).length, 0) / 1000)} KB`);
