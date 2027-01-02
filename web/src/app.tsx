// The whole app: where somebody is, and what stands beside what. SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import type { Box, Mail } from './api';
import { copy, Face, Toast, toast } from './bits';
import { Door, Waiting } from './door';
import { Icon, Logo, type Name } from './icons';
import { Bar, Messages } from './list';
import { usePrefs } from './prefs';
import { Reader } from './reader';
import { Page, SECTIONS, slug, type Section } from './settings';
import { AddAccount, Setup } from './setup';
import { mine, nameOf, ofKind, say, show, useStore, type Place } from './store';
import { Tips } from './tips';
import { called, some } from './words';

const KINDS = ['inbox', 'codes', 'starred', 'drafts', 'sent', 'archive', 'junk', 'trash'] as const;
type Kind = (typeof KINDS)[number];
const NAMES: Record<Kind, string> = { inbox: 'Inbox', codes: 'Codes', starred: 'Starred', drafts: 'Drafts', sent: 'Sent', archive: 'Archive', junk: 'Spam', trash: 'Trash' };

// Where somebody is stands in the address, so that Back works. What somebody searches for does not, because addresses are remembered.
interface Where { place: Place | null; page: 'mail' | 'search' | 'folders' | 'settings' | 'setup' | 'add'; section?: Section; thread?: string }
interface Kept { words?: string; account?: number; from?: boolean }
function where(path: string, kept: Kept): Where {
  const [a = '', b, c] = path.split('/').filter(Boolean), is = (x?: string) => (x && /^[tu]\d{1,18}$/.test(x) ? x : undefined);
  if (a === 'settings') return { place: null, page: 'settings', section: SECTIONS.find((s) => slug(s) === b) };
  if (a === 'setup' || a === 'add') return { place: null, page: a };
  if (a === 'folders') return { place: null, page: 'folders' };
  if (a === 'search') return { place: kept.words ? { words: kept.words } : null, page: 'search', thread: is(b) };
  if (a === 'folder' && b && /^f\d{1,18}$/.test(b)) return { place: { folder: b }, page: 'mail', thread: is(c) };
  return { place: { kind: KINDS.find((k) => k === a) ?? 'inbox' }, page: 'mail', thread: is(b) };
}
const base = (w: Where) => (w.page === 'search' ? '/search' : w.page !== 'mail' ? `/${w.page}` : w.place && 'folder' in w.place ? `/folder/${w.place.folder}` : `/${w.place && 'kind' in w.place ? w.place.kind : 'inbox'}`);
function useWhere(): [Where, Kept, (path: string, kept?: Kept, instead?: boolean) => void] {
  const [, set] = useState(0), kept = (history.state ?? {}) as Kept;
  useEffect(() => { const f = () => set((n) => n + 1); addEventListener('popstate', f); return () => removeEventListener('popstate', f); }, []);
  const go = useCallback((path: string, k: Kept = {}, instead = false) => { history[instead ? 'replaceState' : 'pushState'](k, '', path); set((n) => n + 1); }, []);
  return [where(location.pathname, kept), kept, go];
}
function useMedia(q: string): boolean {
  const [on, set] = useState(() => matchMedia(q).matches);
  useEffect(() => { const m = matchMedia(q), f = () => set(m.matches); f(); m.addEventListener('change', f); return () => m.removeEventListener('change', f); }, [q]);
  return on;
}

interface Item { key: string; name: string; icon: Name; path: string; n?: number; deep?: number }
function places(boxes: Box[], codes: number): { main: Item[]; folders: Item[] } {
  const has = (k: Box['kind']) => boxes.some((b) => b.kind === k), item = (k: Kind, n?: number): Item => ({ key: k, name: NAMES[k], icon: k, path: `/${k}`, n });
  const main = [item('inbox', boxes.filter((b) => b.kind === 'inbox').reduce((n, b) => n + b.unreadThreads, 0)), item('codes', codes), item('starred'), ...(['drafts', 'sent', 'archive', 'junk', 'trash'] as const).filter(has).map((k) => item(k))];
  const own = boxes.filter((b) => !b.kind || b.kind === 'all' || b.kind === 'flagged'), folders: Item[] = [];
  const add = (parent: string | null, deep: number) => { for (const b of own.filter((x) => (own.some((y) => y.id === x.parentId) ? x.parentId : null) === parent).sort((x, y) => x.name.localeCompare(y.name))) { folders.push({ key: b.id, name: b.name, icon: 'folder', path: `/folder/${b.id}`, n: b.unreadThreads, deep }); if (deep < 8) add(b.id, deep + 1); } };
  add(null, 0);
  return { main, folders };
}

function Accounts({ title, count }: { title: string; count?: string }) {
  const s = useStore(), [on, set] = useState(false), box = useRef<HTMLDivElement>(null), one = s.accounts.find((a) => String(a.id) === s.account), n = (id: string) => s.boxes.filter((b) => b.kind === 'inbox' && (id === 'all' || b.account === `a${id}`)).reduce((x, b) => x + b.unreadThreads, 0);
  useEffect(() => {
    if (!on) return;
    box.current?.querySelector<HTMLElement>('[aria-checked=true]')?.focus();
    const f = (e: Event) => { if (e instanceof KeyboardEvent ? e.key === 'Escape' : !box.current?.contains(e.target as Node)) set(false); };
    addEventListener('pointerdown', f); addEventListener('keydown', f);
    return () => { removeEventListener('pointerdown', f); removeEventListener('keydown', f); };
  }, [on]);
  const move = (e: React.KeyboardEvent) => { const l = [...e.currentTarget.querySelectorAll<HTMLElement>('[role=menuitemradio]')], i = l.indexOf(document.activeElement as HTMLElement), to = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: l.length - 1 }[e.key]; if (to !== undefined) { e.preventDefault(); e.stopPropagation(); l[(to + l.length) % l.length]?.focus(); } };
  const pick = (id: string) => { set(false); if (id !== s.account) say({ account: id }); box.current?.querySelector('button')?.focus(); };
  if (s.accounts.length < 2) return <div className="heading"><h1>{title}</h1>{count && <span className="soft">{count}</span>}</div>;
  return (
    <div className="heading" ref={box}>
      <h1><button className="which" aria-haspopup="menu" aria-expanded={on} onClick={() => set(!on)}>{title}<Icon name="down" size={22} width={2.4} /></button></h1><span className="soft one">{one ? one.name : count}</span>
      {on && <div role="menu" aria-label="Accounts" className="menu" onKeyDown={move}>{[{ id: 'all', name: 'All accounts', address: some(s.accounts.length, 'account') }, ...s.accounts].map((a) => { const id = String(a.id); return <button key={id} role="menuitemradio" tabIndex={-1} aria-checked={id === s.account} onClick={() => pick(id)}><Icon name="done" size={20} width={2.4} /><span><b className="one">{a.name}</b><span className="soft one">{a.address}</span></span><span className="soft">{n(id) || ''}</span></button>; })}</div>}
    </div>
  );
}

function Field({ words, find, focus, clear }: { words: string; find: (w: string) => void; focus?: boolean; clear?: () => void }) {
  const [q, set] = useState(words), box = useRef<HTMLInputElement>(null);
  useEffect(() => set(words), [words]);
  useEffect(() => { if (focus) box.current?.focus(); }, []);
  return <form role="search" className="field" onSubmit={(e: FormEvent) => { e.preventDefault(); find(q.trim()); }}><Icon name="search" /><label htmlFor="q" className="hide">Search mail</label><input id="q" ref={box} type="search" enterKeyHint="search" autoComplete="off" value={q} onChange={(e) => set(e.target.value)} placeholder="Search people, words, files" />{(q || clear) && <button type="button" aria-label="Clear the search" onClick={() => { set(''); clear ? clear() : box.current?.focus(); }}><Icon name="close" size={18} /></button>}</form>;
}
// Each of these adds a word to the search, so that somebody learns the words on the way.
function Narrow({ words, find }: { words: string; find: (w: string) => void }) {
  const month = new Date(); month.setDate(1);
  const day = `${month.getFullYear()}/${String(month.getMonth() + 1).padStart(2, '0')}/01`, has = (w: string) => words.split(' ').includes(w);
  return <div className="narrow" role="group" aria-label="Narrow the search">{[['Has a file', 'has:file'], ['Unread', 'is:unread'], [`Since ${month.toLocaleDateString('en-US', { month: 'long' })} 1`, `after:${day}`], ['In the inbox', 'in:inbox']].map(([n, w]) => <button key={w} className="pill" aria-pressed={has(w!)} title={w} onClick={() => find(has(w!) ? words.split(' ').filter((x) => x !== w).join(' ') : `${words} ${w}`.trim())}>{n}</button>)}</div>;
}

export function App({ update }: { update: (() => void) | null }) {
  const s = useStore(), p = usePrefs(), [w, kept, go] = useWhere(), [added, setAdded] = useState(0), phone = useMedia('(max-width: 759px)'), wide = useMedia('(min-width: 1160px)'), night = useMedia('(prefers-color-scheme: dark)'), dark = p.theme === 'dark' || p.theme === 'auto' && night;
  const key = w.place ? nameOf(w.place) : '', list = s.lists.get(key), root = base(w);
  useEffect(() => { show(w.place, w.thread ?? ''); });
  useEffect(() => { const n = w.page === 'settings' ? 'Settings' : w.page === 'search' ? 'Search' : w.page === 'folders' ? 'Folders' : w.page === 'add' ? 'Add an account' : w.page === 'setup' || s.me && s.me.guide < 2 ? 'Setup' : title; document.title = s.phase === 'in' ? `${n} · Mail` : 'GoreeCloud Mail'; });
  useEffect(() => { if (s.phase === 'in' && location.search) history.replaceState(history.state, '', location.pathname); }, [s.phase]);
  // Whoever is new starts with the setup, wherever they wanted to go.
  const first = s.phase === 'in' && s.me!.guide < 2, starting = first || w.page === 'setup' || w.page === 'add';
  const find = (words: string) => (words ? go('/search', { words }, w.page === 'search') : go('/search', {}, w.page === 'search'));
  const openMail = (m: Mail) => go(`${root}/${m.threadId}`, { ...kept, from: true }, !phone && !!w.thread);
  const back = () => go(root, kept, true);
  const box = w.place && 'folder' in w.place ? s.boxes.find((b) => b.id === (w.place as { folder: string }).folder) : undefined;
  const title = w.place && 'kind' in w.place ? NAMES[w.place.kind] : box?.name ?? 'Folder';

  // The keys of the approved settings. They rest while somebody writes.
  const prefix = useRef(0);
  useEffect(() => {
    if (!p.keys || s.phase !== 'in' || starting) return;
    const f = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (e.ctrlKey || e.metaKey || e.altKey || t.closest('input,select,textarea,[role=menu]')) { if (e.key === 'Escape' && t.closest('#q')) t.blur(); return; }
      const g = e.timeStamp - prefix.current < 1200; prefix.current = 0;
      const rows = [...document.querySelectorAll<HTMLElement>('.rows .open')], at = rows.findIndex((r) => r === document.activeElement), on = rows.findIndex((r) => r.getAttribute('aria-current')), i = at >= 0 ? at : on;
      const to = (n: number) => { const r = rows[Math.max(0, Math.min(rows.length - 1, n))]; r?.focus(); r?.scrollIntoView({ block: 'nearest' }); if (r && w.thread && !phone) r.click(); };
      const k = e.key.toLowerCase();
      if (g && (k === 'i' || k === 'c' || k === 's')) go(k === 'i' ? '/inbox' : k === 'c' ? '/codes' : '/settings');
      else if (k === 'g') prefix.current = e.timeStamp;
      else if (k === 'j' || e.key === 'ArrowDown' && at >= 0) to(i + 1);
      else if (k === 'k' || e.key === 'ArrowUp' && at >= 0) to(i - 1);
      else if (k === 'o' && at >= 0) rows[at]!.click();
      else if ((k === 'u' || e.key === 'Escape') && w.thread) { back(); setTimeout(() => (document.querySelector<HTMLElement>('.rows .open') ?? document.body).focus()); }
      else if (k === 'c') { const m = i >= 0 ? s.mails.get(rows[i]!.dataset.id!) : undefined; if (m?.code) void copy(m.code, called(m.from?.[0])); else toast('This message has no code'); }
      else if (e.key === '/') { const q = document.querySelector<HTMLElement>('#q'); if (q) q.focus(); else go('/search'); }
      else return;
      e.preventDefault();
    };
    addEventListener('keydown', f);
    return () => removeEventListener('keydown', f);
  });

  if (s.phase === 'door') return <Door why={s.why} />;
  if (s.phase === 'starting') return <Waiting away={s.away} />;
  const bare = (children: ReactNode) => <div className="app white"><a className="skip" href="#main">Skip to the choices</a>{children}<Toast />{newer}</div>;
  const newer = update && <div className="toast new"><div>A new version of Mail is ready.<button onClick={update}>Use it now</button></div></div>;
  if (first || w.page === 'setup') return bare(<Setup key={first ? 'first' : 'again'} again={!first} end={() => go('/inbox', {}, true)} />);
  if (w.page === 'add') return bare(<AddAccount added={added} setAdded={setAdded} next={() => { setAdded(0); go('/inbox', {}, true); }} back={() => { setAdded(0); go('/settings/accounts', {}, true); }} />);
  const { main, folders } = places(mine(), s.codes), link = (i: Item, children: ReactNode, cls = '') => <a key={i.key} className={cls} href={i.path} aria-current={w.page === 'mail' && root === i.path ? 'page' : undefined} onClick={(e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); go(i.path); }}>{children}</a>;
  const inPage = (path: string, f: () => void) => ({ href: path, onClick: (e: React.MouseEvent) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); f(); } });
  const me = <><Face who={{ name: s.me!.name, email: s.me!.email ?? '' }} size={40} /><span className="one">{called({ name: s.me!.name, email: s.me!.email ?? '' })}<br /><span className="dim">{some(s.accounts.length, 'account')}</span></span></>;
  const fix = (account: number) => go('/settings/accounts', { account });
  const settings = { ...inPage('/settings', () => go('/settings')), 'aria-label': 'Settings and profile', 'aria-current': w.page === 'settings' ? 'page' as const : undefined };

  const side = !phone && (
    <nav className={wide ? 'side' : 'rail'} aria-label="Mailboxes">
      {wide && <div className="brand"><Logo size={36} />Mail</div>}
      <div className="group">{(wide ? main : main.slice(0, 3)).map((i) => link(i, <><Icon name={i.icon} size={wide ? 18 : 22} width={1.8} /><span className="one">{i.name}</span>{wide && !!i.n && <span className="n">{i.n}</span>}</>, 'nav'))}{!wide && <a className="nav" aria-current={w.page === 'folders' || w.page === 'mail' && !['inbox', 'codes', 'starred'].includes(root.slice(1)) ? 'page' : undefined} {...inPage('/folders', () => go('/folders'))}><Icon name="folder" size={22} width={1.9} /><span>Folders</span></a>}</div>
      {wide && folders.length > 0 && <div className="group scroll"><div className="label">Folders</div>{folders.map((i) => link(i, <><Icon name="folder" size={17} width={1.8} /><span className="one">{i.name}</span>{!!i.n && <span className="n">{i.n}</span>}</>, `nav d${i.deep}`))}</div>}
      <a className="me" {...settings}>{me}</a>
    </nav>
  );
  const bottom = phone && !w.thread && w.page !== 'settings' && w.page !== 'search' && (
    <nav className="bottom" aria-label="Main">{([['/inbox', 'inbox', 'Inbox'], ['/codes', 'codes', 'Codes'], ['/folders', 'folder', 'Folders']] as const).map(([path, icon, n]) => <a key={path} aria-current={(path === '/folders' ? w.page === 'folders' || w.page === 'mail' && root !== '/inbox' && root !== '/codes' : root === path) ? 'page' : undefined} {...inPage(path, () => go(path))}><Icon name={icon} size={22} width={1.9} />{n}</a>)}</nav>
  );
  const shell = (children: ReactNode, cls = '') => <div className={`app ${cls}`} data-space={p.space} data-glass={p.glass || undefined}><a className="skip" href="#main">Skip to the messages</a>{side}{children}{bottom}<Toast />{newer}{s.tips && w.page === 'mail' && root === '/inbox' && !w.thread && list?.ready && (list.ids.length > 0 || s.accounts.every((a) => a.fetched)) && <Tips key={phone ? 'phone' : 'wide'} phone={phone} />}</div>;

  if (w.page === 'settings') {
    const now = w.section ?? (phone ? undefined : 'Profile');
    return shell(<main id="main" className="settings" tabIndex={-1}>
      {(!phone || !now) && <div className="sections"><header>{phone && <button className="round" aria-label="Back" onClick={() => go('/inbox')}><Icon name="back" size={22} /></button>}<h1>Settings</h1></header><nav aria-label="Settings">{SECTIONS.map((x) => <a key={x} aria-current={x === now ? 'page' : undefined} {...inPage(`/settings/${slug(x)}`, () => go(`/settings/${slug(x)}`, {}, !phone))}><span>{x}</span>{phone && <Icon name="next" size={18} />}</a>)}</nav></div>}
      {now && <div className="page scroll"><div><header>{phone && <button className="round" aria-label="Back" onClick={() => go('/settings', {}, true)}><Icon name="back" size={22} /></button>}<h2>{now}</h2></header><Page key={now} section={now} account={kept.account} go={go} /></div></div>}
    </main>);
  }
  if (w.page === 'folders') return shell(<main id="main" className="places scroll" tabIndex={-1}><header><h1>Folders</h1>{phone && <a className="you" {...settings}><Face who={{ name: s.me!.name, email: s.me!.email ?? '' }} size={44} /></a>}</header><div>{[...main.slice(2), ...folders].map((i) => link(i, <><Icon name={i.icon} width={1.8} /><span className="one">{i.name}</span>{!!i.n && <span className="soft">{i.n}</span>}</>, `place d${i.deep ?? 0}`))}</div></main>);

  const search = w.page === 'search', words = w.place && 'words' in w.place ? w.place.words : '';
  const count = list?.ready ? search ? some(list.total, 'message') : list.total ? some(list.total, p.threads ? 'conversation' : 'message') : '' : '';
  const column = <main id="main" className="list" tabIndex={-1}>
    {search ? <header className="searching">{phone && <button className="round" aria-label="Back" onClick={() => go('/inbox')}><Icon name="back" size={22} /></button>}<h1 className="hide">Search</h1><Field words={words} find={find} focus={!words} clear={() => go('/inbox')} /><Narrow words={words} find={find} />{words && <p className="soft" role="status">{list?.ready && !list.trouble ? <><b>{count}</b>{list.total > 1 ? ', the newest first' : ''}</> : list?.trouble ? '' : 'Looking through your mail'}</p>}</header>
      : <header><div className="top"><Accounts title={title} count={count} />{phone && <><a className="round" aria-label="Search" {...inPage('/search', () => go('/search'))}><Icon name="search" size={21} /></a><a className="you" {...settings}><Face who={{ name: s.me!.name, email: s.me!.email ?? '' }} size={44} /></a></>}</div>{!phone && <Field words="" find={find} />}</header>}
    <Bar fix={fix} />
    {w.place ? <Messages key={key} place={w.place} on={w.thread} open={openMail} add={() => go('/add')} /> : <div className="tips scroll"><h2>Or type it</h2><dl className="keys">{[['From Ada', 'from:ada'], ['Has a file', 'has:file'], ['Unread', 'is:unread'], ['In the last week', 'newer_than:7d'], ['Exactly these words', '"fence quote"'], ['Not this word', '-invoice']].map(([n, x]) => <div key={x}><dt>{n}</dt><dd><button onClick={() => find(x!)}>{x}</button></dd></div>)}</dl></div>}
  </main>;
  if (phone) return shell(w.thread ? <Reader key={w.thread} thread={w.thread} dark={dark} back={() => (kept.from ? history.back() : back())} /> : column, w.thread || search ? 'white' : '');
  return shell(<>{column}{w.thread ? <Reader key={w.thread} thread={w.thread} dark={dark} /> : <section className="reader" aria-label="Message"><div className="nothing"><h2>Choose a message</h2><p>{ofKind('inbox').length ? 'Codes can be copied from the list without opening anything.' : ''}</p></div></section>}</>);
}
