#!/usr/bin/env python3
"""Asks osv.dev whether a library in a Cargo.lock has a published flaw. It sends only names and versions. Usage: scripts/known_flaws.py reader/Cargo.lock
SPDX-License-Identifier: Apache-2.0"""
import json, sys, tomllib, urllib.request
packages = [p for f in sys.argv[1:] for p in tomllib.load(open(f, 'rb'))['package'] if 'source' in p]
def ask(l): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.osv.dev/v1/querybatch', json.dumps({'queries': [{'package': {'name': n, 'ecosystem': 'crates.io'}, 'version': v} for n, v in l]}).encode(), {'Content-Type': 'application/json'}), timeout=60))['results']
# An old version with a flaw that everybody knows shows that the answer can be trusted.
*found, known = ask([(p['name'], p['version']) for p in packages] + [('smallvec', '1.6.0')])
if not known.get('vulns'): sys.exit('the list of flaws did not answer as it should')
bad = [f"{p['name']} {p['version']}: {', '.join(v['id'] for v in f['vulns'])}" for p, f in zip(packages, found, strict=True) if f.get('vulns')]
print('\n'.join(bad) or f'{len(packages)} libraries, no published flaw.'); sys.exit(bool(bad) or not packages)
