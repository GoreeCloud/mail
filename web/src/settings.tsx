// Settings. Only what already works is here. SPDX-License-Identifier: Apache-2.0
import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import * as api from './api';
import type { Session } from './api';
import { toast } from './bits';
import { signOut } from './door';
import { Icon } from './icons';
import { change, usePrefs, type Prefs } from './prefs';
import { fresh, say, useStore } from './store';
import { long, some } from './words';

declare const VERSION: string;
export const SECTIONS = ['Profile', 'Accounts', 'Look', 'Lists and keys', 'Codes', 'Privacy and safety', 'Support', 'About Mail'] as const;
export type Section = (typeof SECTIONS)[number];
export const slug = (s: string) => s.toLowerCase().replace(/ /g, '-');

const Row = ({ n, h, children }: { n: string; h?: string; children?: ReactNode }) => <div className="setting"><div><div className="n">{n}</div>{h && <div className="soft h">{h}</div>}</div>{children}</div>;
const Switch = ({ n, h, k }: { n: string; h?: string; k: 'glass' | 'codes' | 'threads' | 'keys' }) => { const p = usePrefs(); return <Row n={n} h={h}><button className="sw" role="switch" aria-checked={p[k]} aria-label={n} onClick={() => change({ [k]: !p[k] })} /></Row>; };
function Pick<K extends 'theme' | 'space' | 'text' | 'pictures'>({ n, h, k, of }: { n: string; h?: string; k: K; of: [Prefs[K], string][] }) {
  const p = usePrefs();
  return <Row n={n} h={h}><label className="pick"><span className="hide">{n}</span><select value={p[k]} onChange={(e) => change({ [k]: e.target.value } as Partial<Prefs>)}>{of.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select><Icon name="down" size={18} /></label></Row>;
}
const Out = ({ n, h, to, t }: { n: string; h?: string; to: string; t: string }) => <Row n={n} h={h}><a className="pick" href={to} target="_blank" rel="noopener noreferrer" aria-label={`${n}: ${t}`}>{t}</a></Row>;

function Account({ a, start }: { a: api.Account; start: boolean }) {
  const [on, set] = useState(start), [word, setWord] = useState(''), [sure, setSure] = useState(false), [said, setSaid] = useState(''), [busy, setBusy] = useState(false);
  const act = async (work: () => Promise<unknown>, done: string) => {
    setBusy(true); setSaid('');
    try { await work(); setWord(''); set(false); toast(done); await fresh(); }
    catch (e) { setSaid(e instanceof api.Away ? 'There is no connection.' : 'This did not work. Try again in a minute.'); } finally { setBusy(false); }
  };
  const save = (e: FormEvent) => { e.preventDefault(); if (word) void act(() => api.newPassword(a.id, word), `Mail signs in to ${a.name} again`); };
  return <>
    <Row n={a.name} h={a.address === a.name ? a.host : a.address}><button className="pick" aria-expanded={on} aria-label={`Change ${a.name}`} onClick={() => { set(!on); setSure(false); }}>{on ? 'Close' : 'Change'}</button></Row>
    {on && <form className="inner" onSubmit={save}>
      <label htmlFor={`w${a.id}`}>New password for {a.login}</label>
      <input id={`w${a.id}`} className="f" type="password" autoComplete="off" value={word} onChange={(e) => setWord(e.target.value)} aria-describedby={`h${a.id}`} />
      <p id={`h${a.id}`} className="soft">Many providers want an app password here. It goes to your own server, is locked there, and never comes out again.</p>
      <div className="buttons"><button className="go" disabled={!word || busy}>Save</button>{sure ? <button type="button" className="txt bad" disabled={busy} onClick={() => void act(() => api.removeAccount(a.id), `${a.name} was removed from Mail`)}>Yes, remove it</button> : <button type="button" className="txt bad" onClick={() => setSure(true)}>Remove from Mail</button>}<span role="status" className="soft">{sure && !said ? 'The mail stays at your provider. Here it is deleted at once.' : said}</span></div>
    </form>}
  </>;
}
function Devices() {
  const [l, set] = useState<Session[] | null>(null), [wrong, setWrong] = useState(false);
  const get = () => { setWrong(false); void api.sessions().then(set, () => setWrong(true)); };
  useEffect(get, []);
  if (wrong) return <Row n="Signed-in devices" h="They can’t be shown right now"><button className="pick" onClick={get}>Try again</button></Row>;
  return <>{(l ?? []).map((x) => <Row key={x.id} n={x.here ? 'This browser' : 'Another browser'} h={`Signed in ${long(x.since)}. ${x.here ? 'In use now.' : `Last seen ${long(x.seen)}.`}`}>{x.here ? <button className="pick" onClick={signOut}>Sign out</button> : <button className="pick" onClick={() => void api.endSession(x.id).then(get, get)}>Sign out</button>}</Row>)}</>;
}
export const KEYS: [string, string][] = [['J, K', 'Next, previous message'], ['Enter', 'Open'], ['U', 'Back to the list'], ['C', 'Copy the code'], ['/', 'Search'], ['G I', 'Inbox'], ['G C', 'Codes'], ['G S', 'Settings']];

export function Page({ section, account, go }: { section: Section; account?: number; go: (path: string) => void }) {
  const s = useStore();
  if (section === 'Profile') return <><Row n={s.me?.name || 'No name'} h="Name" /><Row n={s.me?.email ?? 'No address'} h="Email address at GoreeCloud Identity" /><Row n="Sign out" h="Mail and codes leave this browser"><button className="pick" onClick={signOut}>Sign out</button></Row><p className="soft foot">The same profile shows in every app. It is changed at GoreeCloud Identity.</p></>;
  if (section === 'Accounts') return <>{s.accounts.map((a) => <Account key={a.id} a={a} start={a.id === account} />)}{s.accounts.length === 0 && <p className="soft">There is no mail account yet.</p>}<Row n="Add an account"><button className="pick" aria-label="Add an account: Add" onClick={() => go('/add')}>Add</button></Row><p className="soft foot">{some(s.accounts.length, 'account')}. Mail only looks. Nothing at your provider is changed, not even what counts as read.</p></>;
  if (section === 'Look') return <><Pick n="Theme" k="theme" of={[['auto', 'Same as the system'], ['light', 'Light'], ['dark', 'Dark']]} /><Pick n="Space between messages" k="space" of={[['comfortable', 'Comfortable'], ['compact', 'Compact'], ['tight', 'Very compact']]} /><Pick n="Text size" k="text" of={[['small', 'Small'], ['normal', 'Normal'], ['large', 'Large'], ['larger', 'Very large']]} /><Pick n="Sender pictures" h="Your server fetches them" k="pictures" of={[['all', 'Everyone'], ['letters', 'Letters only']]} /><Switch n="Frosted glass" h="See-through panels" k="glass" /></>;
  if (section === 'Lists and keys') return <><Switch n="Show conversations" h="Put a message and its replies together" k="threads" /><Switch n="Keyboard shortcuts" k="keys" /><dl className="keys">{KEYS.map(([k, t]) => <div key={k}><dt>{t}</dt><dd>{k}</dd></div>)}</dl></>;
  if (section === 'Codes') return <><Switch n="Show codes in the list" h="Copy them without opening the message" k="codes" /><Row n="Codes from unproven senders" h="You can still open the message"><span className="pick still">Held back</span></Row></>;
  if (section === 'Privacy and safety') return <><Row n="Pictures from the web" h="They can show that you opened a message"><span className="pick still">Blocked</span></Row><Row n="Usage statistics" h="Mail has none"><span className="pick still">Never</span></Row><h3>Signed-in devices</h3><Devices /></>;
  if (section === 'Support') return <><Out n="Report a problem" h="Public, and needs an account at GitHub. Never write anything from your mail there" to="https://github.com/GoreeCloud/mail/issues/new" t="Write" /><Out n="Report a security problem" h="Goes privately to GoreeCloud Support. Needs an account at GitHub" to="https://github.com/GoreeCloud/support/security/advisories/new" t="Write" /><Out n="Help" h="What works, and what does not yet" to="https://github.com/GoreeCloud/mail/tree/main/docs" t="Open" /><Row n="Show the tips again"><button className="pick" aria-label="Show the tips again: Show" onClick={() => { say({ tips: true }); go('/inbox'); }}>Show</button></Row><Row n="Go through setup again" h="Your mail and settings stay as they are"><button className="pick" aria-label="Go through setup again: Start" onClick={() => go('/setup')}>Start</button></Row><Out n="What is new" to="https://github.com/GoreeCloud/mail/blob/main/docs/CHANGELOGS.md" t="Open" /></>;
  return <><Row n="Version" h="In development"><span className="pick still">{VERSION}</span></Row><Out n="License" h="Apache 2.0" to="https://github.com/GoreeCloud/mail/blob/main/LICENSE" t="Read" /><Out n="Source code" to="https://github.com/GoreeCloud/mail" t="Open" /></>;
}
