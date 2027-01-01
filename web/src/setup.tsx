// The first steps: adding a mail account, and how Mail should look. SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import * as api from './api';
import type { Found } from './api';
import { Face } from './bits';
import { Icon } from './icons';
import { change, usePrefs, type Prefs } from './prefs';
import { fresh, reach, say, useStore } from './store';
import { PAINTS, some } from './words';

// A page with the work on one side and what comes of it on the other.
function Split({ title, count, line, back, mark, side, label, cls = '', children }: { title: string; count?: string; line?: string; back?: () => void; mark?: ReactNode; side: ReactNode; label: string; cls?: string; children: ReactNode }) {
  const head = useRef<HTMLHeadingElement>(null);
  useEffect(() => { head.current?.focus({ preventScroll: true }); }, [title]);
  return <div className={`start ${cls}`}>
    <main id="main" tabIndex={-1}>
      <header>{back && <button className="round" aria-label="Back" onClick={back}><Icon name="back" size={22} /></button>}<div>{count && <p className="count">{count}</p>}<h1 ref={head} tabIndex={-1}>{title}</h1>{line && <p className="lead">{line}</p>}</div>{mark}</header>
      {children}
    </main>
    <aside aria-label={label}>{side}</aside>
  </div>;
}

const ADDRESS = /^[^@\s<>,]+@([^@\s<>,]+\.[a-z]{2,})$/i;
const WRONG: Record<string, string> = {
  refused_password: 'The server did not accept this. Many providers want an app password, which you make on their website.', refused_server: 'The server does not answer. Check its name, or try again in a minute.', refused_certificate: 'The server could not prove who it is, so nothing was sent to it.',
  refused_inside: 'This server is in a private network, and Mail may not open it.', refused_mail: 'The server said something that Mail does not understand.', already_there: 'This account is in Mail already.', too_many: 'There are 20 accounts, and that is the most.', busy: 'That was a lot at once. Try again in a moment.',
  address: 'This is not an email address.', host: 'This is not the name of a server. It looks like imap.example.com.', port: 'A port is a number from 1 to 65535.', login: 'This user name does not work.', name: 'This name does not work.', away: 'There is no connection. Try again when it is back.',
};
const told = (e: unknown) => (e instanceof api.Away ? WRONG.away! : WRONG[e instanceof api.Refused ? e.why : ''] ?? 'This did not work. Try again in a minute.');

export function AddAccount({ count, next, later, back, added, setAdded }: { count?: string; next: () => void; later?: () => void; back?: () => void; added: number; setAdded: (id: number) => void }) {
  const s = useStore(), [address, setAddress] = useState(''), [found, setFound] = useState<Found | null>(null), [own, setOwn] = useState(false), [host, setHost] = useState(''), [port, setPort] = useState('993'), [login, setLogin] = useState(''), [word, setWord] = useState('');
  const [name, setName] = useState(() => ['Home', 'Work'].find((n) => !s.accounts.some((a) => a.name === n)) ?? ''), [color, setColor] = useState(() => Math.max(0, PAINTS.findIndex((_, i) => !s.accounts.some((a) => a.color === i)))), [days, setDays] = useState(365), [said, setSaid] = useState(''), [busy, setBusy] = useState(false);
  const domain = ADDRESS.exec(address.trim())?.[1]?.toLowerCase() ?? '', account = s.accounts.find((a) => a.id === added), paint = PAINTS[account?.color ?? color]![1];
  useEffect(() => {
    setFound(null); setOwn(false); setSaid('');
    if (!domain) return;
    let on = true;
    const t = setTimeout(() => void api.servers(address.trim()).then((f) => { if (!on) return; setFound(f); if (f.kind === 'password') { setHost(f.host); setPort(String(f.port)); } else if (f.kind === 'unknown') { setHost(''); setPort('993'); setOwn(true); } }, (e) => { if (on) setSaid(told(e)); }), 600);
    return () => { on = false; clearTimeout(t); };
  }, [domain]);
  // While mail arrives, the numbers go up. Nothing else says so, because most of it is not in the list yet.
  useEffect(() => {
    if (!account || account.fetched) return;
    const t = setInterval(() => void api.accounts().then((accounts) => say({ accounts }), () => {}), 1000);
    return () => clearInterval(t);
  }, [account?.id, account?.fetched]);
  const connect = async (e: FormEvent) => {
    e.preventDefault();
    if (busy || found?.kind !== 'password' && found?.kind !== 'unknown') return;
    setBusy(true); setSaid('');
    try {
      const a = await api.addAccount({ address: address.trim(), host: host.trim(), port: Number(port) || 0, login: login.trim(), password: word, name: name.trim(), color, days });
      setWord(''); setAdded(a.id); void fresh();
      if (count) void reach(1);
    } catch (x) { setSaid(told(x)); } finally { setBusy(false); }
  };
  const stop = async () => { setBusy(true); try { await api.removeAccount(added); setAdded(0); void fresh(); } catch (x) { setSaid(told(x)); } finally { setBusy(false); } };
  const shown = account?.name || name || 'Account', part = account?.fetched ? 1 : account?.total ? Math.min(1, (account.here ?? 0) / account.total) : 0;
  const provider = found?.kind === 'google' ? ['Gmail', 'Google'] : found?.kind === 'microsoft' ? ['Outlook', 'Microsoft'] : null, ready = found?.kind === 'password' || found?.kind === 'unknown';
  // Next to what it is about, and never behind the buttons of a phone.
  const problem = said && <p className="wrong" role="alert" ref={(e) => e?.scrollIntoView({ block: 'center' })}>{said}</p>;
  const avatar = (size: number) => <span className="avatar" aria-hidden="true" style={{ width: size, height: size, background: paint, fontSize: size * 0.4 }}>{([...shown][0] ?? 'A').toUpperCase()}</span>;
  const Example = ({ who, email, time, text }: { who: string; email: string; time: string; text: string }) => <div className="sample"><i style={{ background: paint }} /><Face who={{ name: who, email }} size={36} /><div><div><b>{who}</b><span>{time}</span></div><p className="one">{text}</p></div></div>;
  return <Split title={account ? account.fetched ? 'Your mail is here' : 'Getting your mail' : 'Add an account'} count={count} back={back} mark={avatar(44)} label="How the account will look" side={<div className="look"><div className="who">{avatar(76)}<div><b>{shown}</b><span>{account?.address ?? (address.trim() || 'name@example.com')}</span></div></div><div className="samples" aria-hidden="true"><Example who="Maya Reed" email="maya@reedfamily.example" time="12:30 PM" text="Christmas dinner: who is bringing what?" /><Example who="Cedar Public Library" email="holds@cedarlibrary.example" time="9:41 AM" text="Two holds are ready for pickup" /></div><p>The color marks this account in lists with all your mail. Only you see it.</p></div>}>
    {account ? <div className="getting">
      <div className="track" role="progressbar" aria-label="Messages that have arrived" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(part * 100)}><span style={{ width: `${part * 100}%` }} /></div>
      <p className="soft" role="status">{account.trouble ? `${account.name} has a problem. Mail keeps trying.` : account.fetched ? `${some(account.total ?? 0, 'message')}. New ones come by themselves.` : account.total === null ? 'Looking how much there is. You can go on already.' : `${(account.here ?? 0).toLocaleString('en-US')} of ${some(account.total, 'message')}, newest first. You can start reading now.`}</p>
      <div className="buttons"><button className="go big" onClick={next}>{count ? 'Next' : 'Open the inbox'}</button>{!account.fetched && <button className="txt" disabled={busy} onClick={() => void stop()}>Stop</button>}</div>{said && <p className="wrong" role="alert">{said}</p>}
    </div> : <form onSubmit={(e) => void connect(e)} noValidate>
      <div><label htmlFor="ad">Email address</label><input id="ad" className="f" type="email" autoComplete="email" spellCheck={false} autoCapitalize="none" value={address} onChange={(e) => setAddress(e.target.value)} aria-describedby="ad-says" />
        <div id="ad-says" role="status" className="says">{provider ? <p><Icon name="done" size={19} width={2.4} /><span><b>{provider[0]} found.</b> {provider[1]} asks for your password on its own page. Mail can’t open that page yet.</span></p> : !domain ? <p>Mail finds the settings for you.</p> : !found && !said ? <p>Looking for the server of {domain}</p> : found?.kind === 'unknown' ? <p>No server found for {domain}. Your provider’s website names it.</p> : null}</div></div>
      {ready && <div className="server">
        {!own ? <><div className="n">Server found, encrypted</div><div className="there"><Icon name="done" size={18} width={2.4} /><span>Incoming</span><span className="soft">{host}, {port}</span></div><button type="button" className="txt" onClick={() => setOwn(true)}>Change the server</button></>
          : <div className="two"><div className="wide"><label htmlFor="ho">Incoming server</label><input id="ho" className="f" autoComplete="off" spellCheck={false} autoCapitalize="none" placeholder={`imap.${domain}`} value={host} onChange={(e) => setHost(e.target.value)} /></div><div className="slim"><label htmlFor="po">Port</label><input id="po" className="f" inputMode="numeric" autoComplete="off" value={port} onChange={(e) => setPort(e.target.value)} /></div><div className="wide"><label htmlFor="lo">User name</label><input id="lo" className="f" autoComplete="off" spellCheck={false} autoCapitalize="none" placeholder={address.trim()} value={login} onChange={(e) => setLogin(e.target.value)} /></div></div>}
        <label htmlFor="pw">App password</label><input id="pw" className="f" type="password" autoComplete="off" placeholder="From your provider’s website" value={word} onChange={(e) => setWord(e.target.value)} aria-describedby="pw-says" /><p id="pw-says" className="small">It is stored encrypted on your server. You can take it back at any time.</p>{problem}
      </div>}
      {!provider && <><div className="two"><div><label htmlFor="nm">Name</label><input id="nm" className="f" autoComplete="off" value={name} onChange={(e) => setName(e.target.value)} /></div><div role="group" aria-label="Color"><div className="n">Color</div><div className="paints">{PAINTS.map(([n, c], i) => <button type="button" key={n} aria-label={n} aria-pressed={i === color} style={{ background: c }} onClick={() => setColor(i)} />)}</div></div></div>
        <div className="two"><div><label htmlFor="fr">Get mail from</label><div className="choose"><select id="fr" className="f" value={days} onChange={(e) => setDays(Number(e.target.value))}><option value={365}>The last year</option><option value={30}>The last 30 days</option><option value={0}>All years</option></select><Icon name="down" size={20} /></div></div><div /></div></>}
      {!ready && problem}
      <div className="buttons ends">{!provider && <button className="go big" disabled={!ready || !word || !host.trim() || busy}>{busy ? 'Signing in' : 'Connect'}{busy && <span className="dot" aria-hidden="true" />}</button>}{later && <button type="button" className="txt" onClick={later}>Not now</button>}</div>
    </form>}
  </Split>;
}

// Made-up mail, to show what a choice does.
const MAIL = [['Northpass', 'signin@northpass.example', '8 min left', 'Your sign-in code', 'northpass.example', '482 913'], ['Maya Reed', 'maya@reedfamily.example', '12:30 PM', 'Christmas dinner: who is bringing what?', 'I have the ham and the rolls. We still need a salad.'], ['Cedar Public Library', 'holds@cedarlibrary.example', '9:41 AM', 'Two holds are ready for pickup', 'The Salt Path and A Field Guide to Owls are waiting.'], ['Ada Okafor', 'ada@okaforfencing.example', 'Yesterday', 'Re: Fence quote', 'Cedar would add about a week.'], ['Rivet Hosting', 'billing@rivethosting.example', 'Yesterday', 'Your December invoice', 'Paid with the card on file.'], ['Lantern School', 'office@lanternschool.example', 'Monday', 'Winter concert, Thursday', 'Doors open at six.'], ['Jonas Berg', 'jonas@bergworks.example', 'Monday', 'Photos from Sunday', 'We met at the lake.'], ['Trail Club', 'news@trail.example', 'Sunday', 'Saturday walk moved to ten', 'Bring boots.']] as const;
function Choice<K extends 'space' | 'theme'>({ n, k, of }: { n: string; k: K; of: [Prefs[K], string][] }) {
  const p = usePrefs();
  return <div role="group" aria-label={n}><div className="n">{n}</div><div className="pills">{of.map(([v, t]) => <button key={v} type="button" className="pill" aria-pressed={p[k] === v} onClick={() => change({ [k]: v } as Partial<Prefs>)}>{t}</button>)}</div></div>;
}
function Yours({ end, back, count }: { end: () => void; back: () => void; count: string }) {
  const p = usePrefs();
  return <Split cls="yours" title="Make it yours" count={count} line="You can change all of this later in Settings." label="How your inbox will look" side={<div className="inbox" data-space={p.space} role="img" aria-label="An inbox with the look that is chosen"><div aria-hidden="true"><h2>Inbox</h2>{MAIL.map(([who, email, time, subject, text, code]) => <div className="row" key={who} data-code={code && p.codes ? true : undefined}><div className="open"><Face who={{ name: who, email }} size={40} /><span className="text"><span className="line"><b className="one from">{who}</b><span className="gap" /><span className={code && p.codes ? 'when due' : 'when'}>{time}</span></span><span className="one subject">{subject}</span><span className="one snippet">{text}</span></span></div>{code && p.codes && <span className="chip"><span>{code}</span><Icon name="copy" size={15} width={2.2} /></span>}</div>)}</div></div>}>
    <Choice n="Space between messages" k="space" of={[['comfortable', 'Comfortable'], ['compact', 'Compact'], ['tight', 'Very compact']]} />
    <Choice n="Look" k="theme" of={[['auto', 'Like my device'], ['light', 'Light'], ['dark', 'Dark']]} />
    <div className="switch keyboard"><span><b>Keyboard shortcuts</b><br /><span className="soft">J and K move, C copies a code</span></span><button className="sw" role="switch" aria-checked={p.keys} aria-label="Keyboard shortcuts" onClick={() => change({ keys: !p.keys })} /></div>
    <div className="buttons ends"><button className="go big" onClick={end}>Open the inbox</button><button className="txt" onClick={back}>Back</button></div>
  </Split>;
}

// Signing in was the first of the three steps. Whoever stopped somewhere goes on there.
export function Setup({ again, end }: { again: boolean; end: () => void }) {
  const s = useStore(), [step, set] = useState(!again && (s.me!.guide > 0 || s.accounts.length > 0) ? 3 : 2), [added, setAdded] = useState(0);
  const on = () => { void reach(1); set(3); };
  return step === 2 ? <AddAccount count="Step 2 of 3" next={on} later={added ? undefined : on} added={added} setAdded={setAdded} /> : <Yours count="Step 3 of 3" end={() => { void reach(2); end(); }} back={() => set(2)} />;
}
