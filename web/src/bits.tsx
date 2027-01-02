// Small pieces that several screens use. SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, useState } from 'react';
import type { Mail, Person } from './api';
import { Icon } from './icons';
import { usePicture } from './pictures';
import { usePrefs } from './prefs';
import { called, color, halves, left, letter } from './words';

// The time, for everything that counts down. It rests while nobody looks.
export function useNow(every: number): number {
  const [now, set] = useState(Date.now);
  useEffect(() => { const t = setInterval(() => { if (!document.hidden) set(Date.now()); }, every); return () => clearInterval(t); }, [every]);
  return now;
}
// A picture only ever comes with a proven sender. Everybody else has a letter, or a shield as a warning.
export function Face({ who, trust, picture, size }: { who?: Person | null; trust?: Mail['trust']; picture?: string | null; size: number }) {
  const on = usePrefs().pictures === 'all' && trust === 'proven', url = usePicture(on ? picture : null);
  if (trust === 'failed' || trust === 'unproven') return <span className="face shield" style={{ width: size, height: size }} aria-hidden="true"><svg width={size} height={size} viewBox="0 0 48 48"><rect width="48" height="48" fill="#6A7394" /><path d="M24 11.500l10 3.800v7.200c0 6.500-4.300 10.500-10 12.500-5.700-2-10-6-10-12.500v-7.200zM24 18v7M24 29.500v.2" fill="none" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" /></svg></span>;
  if (url) return <span className="face photo" style={{ width: size, height: size }} aria-hidden="true"><img src={url} alt="" width={size} height={size} /></span>;
  return <span className="face" style={{ width: size, height: size, background: color(who), fontSize: size * 0.42 }} aria-hidden="true">{letter(who)}</span>;
}

let tell: (text: string) => void = () => {};
export const toast = (text: string) => tell(text);
export function Toast() {
  const [text, set] = useState(''), t = useRef<ReturnType<typeof setTimeout>>(undefined);
  tell = (x) => { clearTimeout(t.current); set(x); t.current = setTimeout(() => set(''), 5000); };
  return <div role="status" className="toast">{text && <div>{text}</div>}</div>;
}
export async function copy(code: string, from: string): Promise<boolean> {
  try { await navigator.clipboard.writeText(code); } catch { toast('The browser did not allow copying'); return false; }
  toast(`Code from ${from} copied`);
  return true;
}
// A small box with the code. The message stays closed.
export function Code({ m, done, copied }: { m: Mail; done: boolean; copied: () => void }) {
  const now = useNow(m.codeExpires && Date.parse(m.codeExpires) - Date.now() < 90000 ? 1000 : 10000), over = !!m.codeExpires && left(m.codeExpires, now).over, who = called(m.from?.[0]), s = done ? 'done' : over ? 'old' : 'new';
  return <button className="chip" data-s={s} aria-label={`${done ? 'Copied. Copy again:' : 'Copy'} code ${m.code} from ${who}${over ? ', expired' : ''}`} onClick={() => void copy(m.code!, who).then((ok) => { if (ok) copied(); })}><span>{halves(m.code!)}</span><Icon name={done ? 'done' : over ? 'over' : 'copy'} size={15} width={2.2} /></button>;
}
export function Left({ until }: { until: string }) {
  const near = Date.parse(until) - Date.now() < 90000, l = left(until, useNow(near ? 1000 : 10000));
  return <span className={l.soon ? 'when low' : 'when due'}>{l.text}</span>;
}
// Words that were found come between <mark> and </mark>, and the rest has its signs written as in HTML. It is taken apart, never shown as HTML.
export function Marked({ text }: { text: string }) {
  const plain = (t: string) => t.replace(/&(lt|gt|quot|#39|#x27|amp);/g, (_, n: string) => ({ lt: '<', gt: '>', quot: '"', '#39': "'", '#x27': "'", amp: '&' })[n]!);
  return <>{text.split(/(<mark>.*?<\/mark>)/).map((p, i) => (p.startsWith('<mark>') ? <mark key={i}>{plain(p.slice(6, -7))}</mark> : plain(p)))}</>;
}
