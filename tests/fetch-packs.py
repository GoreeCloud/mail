#!/usr/bin/env python3
"""Downloads the translations of Moodle's email code and of WordPress Two-Factor, which are not kept in a repository.
Reads only the one small file it needs from every Moodle language pack, one request at a time. Their texts are data, never run, and never copied into this repository.
Meant to run by hand, not in every check. These files have no fixed revision. The last line is a checksum of everything, to see whether they changed. Usage: tests/fetch-packs.py FOLDER
SPDX-License-Identifier: Apache-2.0"""
import hashlib, io, json, re, sys, time, urllib.request, zipfile
from pathlib import Path

def get(url, part=None):
    q = urllib.request.Request(url, headers={'User-Agent': 'GoreeCloud-Mail-tests', **({'Range': f'bytes={part[0]}-{part[1]}'} if part else {})})
    with urllib.request.urlopen(q, timeout=30) as a: return a.read(), a.headers
class Far(io.RawIOBase):
    """A file on a server, read in pieces."""
    def __init__(s, url): s.url = url; s.at = 0; s.size = int(get(url, (0, 0))[1]['Content-Range'].split('/')[1]); s.tail = max(0, s.size - 131072); s.end = get(url, (s.tail, s.size - 1))[0]
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.at
    def seek(s, to, how=0): s.at = to + (0, s.at, s.size)[how]; return s.at
    def read(s, n=-1):
        n = s.size - s.at if n < 0 else min(n, s.size - s.at)
        if n <= 0: return b''
        b = s.end[s.at - s.tail:s.at - s.tail + n] if s.at >= s.tail else get(s.url, (s.at, s.at + n - 1))[0]
        s.at += len(b); return b

out = Path(sys.argv[1]); MOODLE = 'https://packaging.moodle.org/langpack/5.0/'; PRESS = 'https://translate.wordpress.org/'
(out/'moodle').mkdir(parents=True, exist_ok=True); (out/'wordpress').mkdir(exist_ok=True)
for name in sorted(set(re.findall(r'"([a-z_]+)\.zip"', get('https://download.moodle.org/langpack/5.0/')[0].decode()) or re.findall(r'\b([a-z_]+)\.zip', get('https://download.moodle.org/langpack/5.0/')[0].decode()))):
    try: (out/'moodle'/(name + '.php')).write_bytes(zipfile.ZipFile(Far(MOODLE + name + '.zip')).read(name + '/factor_email.php'))
    except KeyError: pass    # This language has no such file.
    time.sleep(.2)
for x in json.loads(get(PRESS + 'api/projects/wp-plugins/two-factor/stable/')[0])['translation_sets']:
    if x['percent_translated'] > 0: (out/'wordpress'/f"{x['locale']}-{x['slug']}.po").write_bytes(get(PRESS + f"projects/wp-plugins/two-factor/stable/{x['locale']}/{x['slug']}/export-translations/?format=po")[0]); time.sleep(.5)
files = sorted([*out.glob('moodle/*'), *out.glob('wordpress/*')])
print(len(files), 'files', hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest())
