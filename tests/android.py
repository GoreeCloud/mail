#!/usr/bin/env python3
"""Runs the code engine on one Android device through its Kotlin interface and compares every answer with Linux.

Usage: tests/engine.py --save CODES and tests/organize.py --save LISTS, then tests/android.py CODES LISTS. CODI names the compiler, KOTLIN_LIB the `lib` folder of a Gradle.
ANDROID_SERIAL picks the device if there are several. Nothing is installed: the files go to a folder of their own in
/data/local/tmp, which is removed afterwards. SPDX-License-Identifier: Apache-2.0"""
import os, re, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; CODI = os.environ.get('CODI', 'codi'); done = bad = 0
def ok(good, what, more=''):
    global done, bad
    done += 1; bad += not good; print(('ok    ' if good else 'FAIL  ') + what + ('' if good else f'\n{str(more)[-1500:]}'), flush=True); return good
def run(*a): return subprocess.run([str(x) for x in a], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
sdk = Path(os.environ.get('ANDROID_HOME') or Path.home()/'Android/Sdk'); tools = max((p for p in (sdk/'build-tools').iterdir() if '-' not in p.name), key=lambda p: [int(x) for x in re.findall(r'\d+', p.name)])
adb = shutil.which('adb') or sdk/'platform-tools/adb'; sh = lambda c: run(adb, 'shell', c)
lib = Path(os.environ['KOTLIN_LIB']); jars = [str(p) for p in sorted(lib.glob('*.jar')) if re.match(r'(kotlin-(compiler|stdlib|script|reflect|daemon)|annotations-|trove4j|kotlinx-coroutines)', p.name)]; std = next(p for p in jars if re.search(r'/kotlin-stdlib-[\d.]+\.jar$', p))
if run(adb, 'get-state').stdout.strip() != 'device': sys.exit('no single Android device; set ANDROID_SERIAL if there are several')
os.environ['ANDROID_SERIAL'] = run(adb, 'get-serialno').stdout.strip()    # Another device may join during the test.
prop = lambda n: sh(f'getprop {n}').stdout.strip(); abi = prop('ro.product.cpu.abi')
print(f"Android {prop('ro.build.version.release')} (API {prop('ro.build.version.sdk')}), {abi}, {'emulator' if prop('ro.kernel.qemu') == '1' or prop('ro.boot.qemu') == '1' else 'phone'}")
with tempfile.TemporaryDirectory() as t:
    t = Path(t); r = run(CODI, 'build', 'engine/mail_engine.codi', '--library', '--target', 'android', '--kotlin', 'com.goreecloud.mail.engine', '-o', t/'o'); ok(r.returncode == 0, 'builds for Android', r.stderr) or sys.exit(1)
    for so in sorted((t/'o/jniLibs').glob('*/*.so')):
        b = so.read_bytes(); at, = struct.unpack_from('<Q', b, 32); size, n = struct.unpack_from('<HH', b, 54); heads = [struct.unpack_from('<IIQQQQQQ', b, at + i * size) for i in range(n)]
        ok(all(h[7] >= 16384 for h in heads if h[0] == 1), f'{so.parent.name}: laid out for pages of 16 KB, {len(b) // 1024} KB', heads)
    kt = next((t/'o').glob('*.kt')); r = run('java', '-cp', os.pathsep.join(jars), 'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler', '-no-stdlib', '-no-reflect', '-cp', std, '-jvm-target', '1.8', '-d', t/'a.jar', kt, 'tests/Phone.kt'); ok(r.returncode == 0, 'the Kotlin interface compiles', r.stderr) or sys.exit(1)
    r = run(tools/'d8', '--release', '--min-api', '24', '--output', t/'dex.jar', t/'a.jar', std); ok(r.returncode == 0, 'and becomes Android code', r.stderr) or sys.exit(1)
    far = f'/data/local/tmp/mail-engine-{os.getpid()}'
    try:
        sh(f'mkdir -p {far}'); [run(adb, 'push', p, far + '/' + n) for p, n in ((t/'o/jniLibs'/abi/'libmail_engine.so', 'libmail_engine.so'), (t/'dex.jar', 'dex.jar'), (Path(sys.argv[1]).resolve(), 'all.tsv'), (Path(sys.argv[2]).resolve(), 'lists.tsv'))]
        r = sh(f'cd {far} && CLASSPATH={far}/dex.jar LD_LIBRARY_PATH={far} app_process -Xcheck:jni -Djava.library.path={far} {far} PhoneKt {far}/all.tsv {far}/lists.tsv </dev/null 2>&1; echo "exit $?"')
        ok(re.search(r'^\d+ messages, 0 different, 0 different from four threads\r?$', r.stdout, re.M) and re.search(r'^\d{4,} questions about lists and times, 0 different', r.stdout, re.M) and 'exit 0' in r.stdout, 'gives the same answers as Linux', r.stdout + r.stderr); print(r.stdout.strip())
    finally: sh(f'rm -r {far}'); ok('No such file' in sh(f'ls -d {far} 2>&1').stdout, 'nothing is left on the device')
print(f'{done} checks, {bad} failed'); sys.exit(bad > 0)
