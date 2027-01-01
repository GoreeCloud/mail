// A few tips after the setup. Each one points at the real thing, and nobody has to read them. SPDX-License-Identifier: Apache-2.0
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { reach, say, useStore } from './store';

const SAYS = {
  code: ['Copy a code from here', 'Click the code. It is copied, and the message stays closed.', 'Tap the code. It is copied, and the message stays closed.'],
  codes: ['All your codes in one place', 'Codes keeps every sign-in code until it expires.'],
  search: ['Find anything', 'Type a person, a word or a file name.'],
  shield: ['This shield is a warning', 'Mail could not prove who sent this. It holds back codes and links from such senders.'],
} as const;
type Tip = keyof typeof SAYS;
const WHERE: Record<Tip, string> = { code: '.rows .chip', codes: '.side a[href="/codes"],.rail a[href="/codes"],.bottom a[href="/codes"]', search: '.list .field', shield: '.rows .shield' };
const there = (t: Tip) => document.querySelector<HTMLElement>(WHERE[t]);
// Only what is on the page right now. Without a code in the list, the tip points at the place where codes will be.
const choose = (phone: boolean): Tip[] => (phone ? (['code', 'codes', 'shield'] as const) : ([there('code') ? 'code' : 'codes', 'search', 'shield'] as const)).filter(there);

interface Spot { tip: React.CSSProperties; arrow: React.CSSProperties; ring: React.CSSProperties }
const WIDTH = 296, between = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
function spot(t: Tip, phone: boolean, high: number): Spot | null {
  const goal = there(t), app = document.querySelector<HTMLElement>('.app');
  if (!goal || !app) return null;
  // The whole app can be larger or smaller, and what is inside counts in its own measure.
  const zoom = Number(getComputedStyle(document.getElementById('root')!).zoom) || 1, all = app.getBoundingClientRect(), g = goal.getBoundingClientRect();
  const x = (n: number) => (n - all.left) / zoom, y = (n: number) => (n - all.top) / zoom, W = all.width / zoom, H = all.height / zoom, left = x(g.left), right = x(g.right), top = y(g.top), bottom = y(g.bottom), cx = (left + right) / 2, cy = (top + bottom) / 2;
  const ring = { left, top, width: right - left, height: bottom - top, borderRadius: getComputedStyle(goal).borderRadius };
  const beside = phone || t === 'shield' ? W : t === 'codes' ? right + 16 : x(document.querySelector('.list')!.getBoundingClientRect().right) + 16;
  if (beside + WIDTH + 12 <= W) { const at = between(cy - 41, 12, H - high - 12); return { ring, tip: { left: beside, top: at }, arrow: { left: -7, top: between(cy - at - 9, 14, high - 32) } }; }
  const bar = phone ? document.querySelector('.bottom')?.getBoundingClientRect().top : undefined, floor = t !== 'codes' && bar !== undefined ? y(bar) : H, l = between(cx - WIDTH / 2, phone ? 16 : x(document.querySelector('.list')!.getBoundingClientRect().left) + 12, W - WIDTH - 16), arrow = between(cx - l - 9, 16, WIDTH - 34);
  return bottom + 16 + high + 8 <= floor && t !== 'shield' ? { ring, tip: { left: l, top: bottom + 16 }, arrow: { left: arrow, top: -7 } } : top - 16 - high >= 8 ? { ring, tip: { left: l, top: top - 16 - high }, arrow: { left: arrow, bottom: -7 } } : { ring, tip: { left: l, top: bottom + 16 }, arrow: { left: arrow, top: -7 } };
}

export function Tips({ phone }: { phone: boolean }) {
  const s = useStore(), [tips, setTips] = useState<Tip[]>([]), [n, set] = useState(0), [at, setAt] = useState<Spot | null>(null), box = useRef<HTMLDivElement>(null), touch = matchMedia('(pointer: coarse)').matches;
  const t = tips[n], over = tips.length > 0 && n >= tips.length, end = () => set(tips.length);
  useEffect(() => { const w = setTimeout(() => setTips(choose(phone)), 300); return () => clearTimeout(w); }, [phone]);
  // Mail may still be arriving. What shows up meanwhile gets its tip, too, and what somebody has seen stays as it was.
  useEffect(() => setTips((was) => {
    if (n >= was.length) return was;
    const seen = was.slice(0, n + 1), more = choose(phone).filter((x) => !seen.includes(x) && (phone || !x.startsWith('code')));
    return seen.length + more.length === was.length ? was : [...seen, ...more];
  }), [s.lists, n, phone]);
  // Whoever has seen the end is not shown them again by themselves, also on another device.
  useEffect(() => { if (!over) return; void reach(3); return () => say({ tips: false }); }, [over]);
  useEffect(() => { if (t) there(t)?.scrollIntoView({ block: t === 'code' || t === 'shield' ? 'center' : 'nearest' }); }, [t]);
  useLayoutEffect(() => {
    if (!t) return;
    const look = () => { const now = spot(t, phone, box.current?.offsetHeight ?? 150); if (now) setAt(now); else set((x) => x + 1); };
    look();
    addEventListener('scroll', look, true); addEventListener('resize', look);
    return () => { removeEventListener('scroll', look, true); removeEventListener('resize', look); };
  }, [t, phone, s.lists, s.accounts, s.away]);
  useEffect(() => { if (at) box.current?.focus({ preventScroll: true }); }, [t, !at]);
  // Whoever does the thing needs no button.
  useEffect(() => {
    if (t !== 'code') return;
    const goal = there('code'); let w: ReturnType<typeof setTimeout> | undefined;
    const f = () => { w = setTimeout(() => set((x) => x + 1), 700); };
    goal?.addEventListener('click', f);
    return () => { goal?.removeEventListener('click', f); clearTimeout(w); };
  }, [t]);
  if (over) return <div className="tips-over" role="status"><span>That is all. You find these tips again in Settings, Support.</span><button className="tb" onClick={() => say({ tips: false })}>Close</button></div>;
  if (!t) return null;
  return <>
    {at && <span className="ring" style={at.ring} aria-hidden="true" />}
    <div className="tip" role="dialog" aria-labelledby="tip-name" aria-describedby="tip-says" tabIndex={-1} ref={box} style={at?.tip ?? { visibility: 'hidden' }} onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); end(); } }}>
      <i aria-hidden="true" style={at?.arrow} /><b id="tip-name">{SAYS[t][0]}</b><p id="tip-says">{(touch && SAYS[t][2 as 1]) || SAYS[t][1]}</p>
      <div><button className="tb" onClick={end}>Skip</button><span>{n + 1} of {tips.length}</span>{n > 0 && <button className="tb" onClick={() => set(n - 1)}>Back</button>}<button className="tb main" onClick={() => set(n + 1)}>{n === tips.length - 1 ? 'Finish' : 'Next'}</button></div>
    </div>
  </>;
}
