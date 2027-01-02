// What the app knows at the moment, and how it stays right. Nothing of it is kept when the page is closed. SPDX-License-Identifier: Apache-2.0
import { useSyncExternalStore } from 'react';
import * as api from './api';
import type { Account, Box, Kind, Mail, Me, Whole } from './api';
import { forget } from './pictures';
import { prefs } from './prefs';

export type Place = { kind: 'inbox' | 'codes' | 'starred' | 'drafts' | 'sent' | 'archive' | 'junk' | 'trash' } | { folder: string } | { words: string };
export interface List { ids: string[]; total: number; ready: boolean; more: boolean; trouble: string }
export interface Talk { ids: string[]; mails: Map<string, Whole>; trouble: string }
interface State {
  phase: 'starting' | 'door' | 'in'; why: string; me: Me | null; accounts: Account[]; boxes: Box[]; away: boolean; account: string;
  mails: Map<string, Mail>; counts: Map<string, number>; lists: Map<string, List>; talks: Map<string, Talk>; marks: Map<string, { subject: string | null; preview: string | null }>; codes: number; newer: boolean; tips: boolean;
}
const empty: State = { phase: 'starting', why: '', me: null, accounts: [], boxes: [], away: false, account: 'all', mails: new Map(), counts: new Map(), lists: new Map(), talks: new Map(), marks: new Map(), codes: 0, newer: false, tips: false };
let s: State = empty;
const told = new Set<() => void>();
function set(next: Partial<State>): void { s = { ...s, ...next }; for (const f of told) f(); }
export const state = () => s;
export const useStore = () => useSyncExternalStore((f) => { told.add(f); return () => { told.delete(f); }; }, state);
export const say = set;

const PAGE = 50, MOST = 500;
const scope = () => (s.account === 'all' ? 'all' : `a${s.account}`);
export const nameOf = (p: Place) => `${scope()} ${prefs().threads} ${'kind' in p ? p.kind : 'folder' in p ? p.folder : `? ${p.words}`}`;
export const mine = () => s.boxes.filter((b) => s.account === 'all' || b.account === `a${s.account}`);
export const ofKind = (k: Kind) => mine().filter((b) => b.kind === k);

// None if there is nowhere to look, such as an archive that no account has.
function filter(p: Place): object | null {
  if ('words' in p) return { sentence: p.words };
  if ('folder' in p) return { inMailbox: p.folder };
  if (p.kind === 'codes') return { hasCode: true };
  if (p.kind === 'starred') return { hasKeyword: '$flagged' };
  const l = ofKind(p.kind);
  return l.length === 0 ? null : l.length === 1 ? { inMailbox: l[0]!.id } : { operator: 'OR', conditions: l.map((b) => ({ inMailbox: b.id })) };
}

// Everything that goes wrong ends here, so that each kind of trouble looks the same everywhere.
function failed(e: unknown): string {
  if (e instanceof api.SignedOut) { leave('expired'); return ''; }
  if (e instanceof api.Away) { set({ away: true }); again(); return 'away'; }
  return e instanceof api.Refused ? e.why : 'error';
}
export function leave(why: string): void {
  stop();
  forget();
  set({ ...empty, phase: 'door', why });
}

let begun = false;
export async function start(): Promise<void> {
  if (begun) return;
  begun = true;
  const why = new URLSearchParams(location.search).get('why') ?? '';
  let out = '';
  try { out = sessionStorage.getItem('mail.out') ?? ''; sessionStorage.removeItem('mail.out'); } catch { /* Then it just asks to sign in. */ }
  try {
    const [me, accounts] = await Promise.all([api.me(), api.accounts()]);
    set({ me, accounts });
    await boxes();
    set({ phase: 'in', away: false, tips: me.guide === 2 });
    listen();
  } catch (e) {
    if (e instanceof api.SignedOut) set({ phase: 'door', why: why || (out && 'out') });
    else if (e instanceof api.Away) { set({ phase: 'starting', away: true }); again(); }
    else set({ phase: 'door', why: 'broken' });
  } finally { begun = false; }
}
// How far somebody is with the setup and the tips. If it can't be kept, they see a step once more the next time, and nothing else.
export async function reach(step: number): Promise<void> {
  if (!s.me || s.me.guide >= step) return;
  set({ me: { ...s.me, guide: step } });
  try { await api.guide(step); } catch (e) { failed(e); }
  // The tips point at real mail, so the list has to be up to date first.
  if (step === 2) { await fresh(); if (s.me?.guide === 2) set({ tips: true }); }
}
let waiting: ReturnType<typeof setTimeout> | undefined, tries = 0;
function again(): void {
  if (waiting) return;
  waiting = setTimeout(() => { waiting = undefined; void (s.phase === 'starting' ? start() : fresh()); }, Math.min(30000, 1000 * 2 ** tries++) * (0.8 + Math.random() * 0.4));
}
export function retry(): void { clearTimeout(waiting); waiting = undefined; tries = 0; void (s.phase === 'starting' ? start() : fresh()); }

async function boxes(): Promise<void> {
  const [b, c] = await api.jmap(['Mailbox/get', { accountId: 'all', ids: null }], ['Email/query', { accountId: 'all', filter: { hasCode: true }, collapseThreads: true, limit: 0, calculateTotal: true }]);
  set({ boxes: b!.list as Box[], codes: c!.total as number });
}

async function page(p: Place, from: number, many: number): Promise<{ ids: string[]; total: number }> {
  const f = filter(p);
  if (!f) return { ids: [], total: 0 };
  const a = { accountId: scope() }, up = { property: 'receivedAt', isAscending: false };
  const [q, g, t, w] = await api.jmap(
    ['Email/query', { ...a, filter: f, sort: [up], collapseThreads: prefs().threads && !('words' in p), position: from, limit: many, calculateTotal: true, clock: api.clock() }],
    ['Email/get', { ...a, '#ids': { resultOf: '0', name: 'Email/query', path: '/ids' }, properties: api.CARD }],
    ['Thread/get', { ...a, '#ids': { resultOf: '1', name: 'Email/get', path: '/list/*/threadId' } }],
    ...('words' in p ? [['SearchSnippet/get', { ...a, filter: f, '#emailIds': { resultOf: '0', name: 'Email/query', path: '/ids' }, clock: api.clock() }] as api.Ask] : []));
  const mails = new Map(s.mails), counts = new Map(s.counts), marks = new Map(s.marks);
  for (const m of g!.list as Mail[]) mails.set(m.id, m);
  for (const x of t!.list as { id: string; emailIds: string[] }[]) counts.set(x.id, x.emailIds.length);
  if ('words' in p) { for (const x of (w!.list as { emailId: string; subject: string | null; preview: string | null }[])) marks.set(x.emailId, x); }
  set({ mails, counts, marks });
  // A message can go away between two questions.
  return { ids: (q!.ids as string[]).filter((i) => mails.has(i)), total: q!.total as number };
}
const busy = new Set<string>();
export async function load(p: Place, more = false): Promise<void> {
  const key = nameOf(p), was = s.lists.get(key);
  if (busy.has(key) || (was?.ready && !more) || (more && !was?.more)) return;
  busy.add(key);
  try {
    const from = more ? was!.ids.length : 0, got = await page(p, from, PAGE);
    const ids = more ? [...new Set([...was!.ids, ...got.ids])] : got.ids;
    put(key, { ids, total: got.total, ready: true, more: got.ids.length === PAGE && ids.length < got.total, trouble: '' });
  } catch (e) {
    const trouble = failed(e);
    // Without a connection, everything stays as it is until it is back.
    if (trouble && trouble !== 'away') put(key, { ids: was?.ids ?? [], total: was?.total ?? 0, ready: true, more: false, trouble });
  } finally { busy.delete(key); }
}
function put(key: string, l: List): void { const lists = new Map(s.lists); lists.set(key, l); set({ lists }); }

export async function open(thread: string): Promise<void> {
  try {
    const [t] = await api.jmap(['Thread/get', { accountId: 'all', ids: [thread] }]);
    const ids = (t!.list[0]?.emailIds ?? []) as string[], was = s.talks.get(thread), mails = new Map([...(was?.mails ?? [])].filter(([i]) => ids.includes(i)));
    const lack = ids.filter((i) => !s.mails.has(i));
    if (lack.length) { const [g] = await api.jmap(['Email/get', { accountId: 'all', ids: lack.slice(-MOST), properties: api.CARD }]); const all = new Map(s.mails); for (const m of g!.list as Mail[]) all.set(m.id, m); set({ mails: all }); }
    talk(thread, { ids: ids.filter((i) => s.mails.has(i)), mails, trouble: ids.length ? '' : 'gone' });
  } catch (e) { const trouble = failed(e); if (trouble && trouble !== 'away') talk(thread, { ids: s.talks.get(thread)?.ids ?? [], mails: s.talks.get(thread)?.mails ?? new Map(), trouble }); }
}
export async function whole(thread: string, id: string): Promise<string> {
  try {
    const [g] = await api.jmap(['Email/get', { accountId: 'all', ids: [id], properties: api.WHOLE, fetchAllBodyValues: true, maxBodyValueBytes: 1000000 }]);
    const m = g!.list[0] as Whole | undefined, t = s.talks.get(thread);
    if (!m || !t) return 'gone';
    // Only the last few conversations stay open, so that a long day does not fill the memory.
    talk(thread, { ...t, mails: new Map(t.mails).set(id, m) });
    return '';
  } catch (e) { return failed(e); }
}
function talk(thread: string, t: Talk): void {
  const talks = new Map(s.talks); talks.delete(thread); talks.set(thread, t);
  while (talks.size > 20) talks.delete(talks.keys().next().value!);
  set({ talks });
}

// Something is new. What is on the screen is asked for again, and the rest when somebody looks at it.
let shown: Place | null = null, reading = '', at = '', run: Promise<void> | undefined, once = false;
export function show(p: Place | null, thread: string): void { shown = p; reading = thread; }
// Whoever asks while it is going on waits for one more round, so what they see afterwards is right.
function fresh(): Promise<void> {
  if (run) { once = true; return run; }
  return run = round().finally(() => { run = undefined; });
}
async function round(): Promise<void> {
  try {
    do {
      once = false;
      const accounts = await api.accounts();
      set({ accounts });
      if (!accounts.some((a) => String(a.id) === s.account)) set({ account: 'all' });
      await boxes();
      const key = shown && nameOf(shown), was = key ? s.lists.get(key) : undefined;
      const lists = new Map<string, List>();
      if (key && was) lists.set(key, was);
      // A search stays as it was found, until somebody searches again.
      if (shown && key && !('words' in shown)) {
        const many = Math.min(MOST, Math.max(PAGE, was?.ids.length ?? 0)), got = await page(shown, 0, many);
        lists.set(key, { ids: got.ids, total: got.total, ready: true, more: got.ids.length === many && got.ids.length < got.total, trouble: '' });
      }
      set({ lists, away: false });
      tries = 0;
      if (reading) await open(reading);
      if (!news && Date.now() > quiet) listen();
    } while (once);
  } catch (e) { failed(e); }
}
// The service tells only so many windows at the same time. The others ask by themselves, once a minute.
let news: EventSource | undefined, quiet = 0;
function listen(): void {
  news?.close();
  news = new EventSource('/api/events?types=*&closeafter=no&ping=30');
  news.addEventListener('state', (e) => {
    const now = (JSON.parse((e as MessageEvent<string>).data) as { changed: Record<string, { Email: string }> }).changed.all?.Email ?? '';
    const other = at !== '' && now !== at || s.away;
    at = now;
    if (other) void fresh();
  });
  // A line that breaks comes back by itself, and if the service refuses, it does not. Either way, a question shows what is wrong.
  news.onerror = () => { if (news?.readyState === EventSource.CLOSED) { news = undefined; quiet = Date.now() + 60000; } again(); };
}
function stop(): void { news?.close(); news = undefined; at = ''; clearTimeout(waiting); waiting = undefined; shown = null; }
// A laptop that was asleep, or a phone that comes back to the app.
addEventListener('online', () => { if (s.away) retry(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && s.phase === 'in' && (s.away || !news)) retry(); });
let minute = 0;
setInterval(() => { if (!document.hidden && s.phase === 'in' && !s.away && (!news || ++minute % 5 === 0)) void fresh(); }, 60000);
export { fresh };
