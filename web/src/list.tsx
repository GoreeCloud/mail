// The list of messages. Codes can be copied from here without opening anything. SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Mail } from './api';
import { Strip } from './art';
import { Code, Face, Left, Marked } from './bits';
import { Icon } from './icons';
import { usePrefs } from './prefs';
import { load, nameOf, retry, useStore, type Place } from './store';
import { called, PAINTS, short } from './words';

const copies = new Set<string>();
function Row({ m, place, on, open }: { m: Mail; place: Place; on: boolean; open: (m: Mail) => void }) {
  const s = useStore(), p = usePrefs(), [done, setDone] = useState(copies.has(m.id));
  const words = 'words' in place, sent = 'kind' in place && (place.kind === 'sent' || place.kind === 'drafts') || s.boxes.some((b) => m.mailboxIds[b.id] && b.kind === 'sent') && !s.boxes.some((b) => m.mailboxIds[b.id] && b.kind === 'inbox');
  const who = sent ? m.to?.[0] : m.from?.[0], unread = !m.keywords.$seen, many = s.counts.get(m.threadId) ?? 1, code = p.codes && !!m.code, mark = words ? s.marks.get(m.id) : undefined;
  const from = s.accounts.length > 1 && s.account === 'all' ? s.accounts.find((a) => `a${a.id}` === m.account) : undefined, account = from?.name;
  const text = m.trouble ? 'This message could not be read' : code ? (done ? 'Copied' : m.codeSite ?? m.preview) : m.codeHeld ? 'Code held back. Sender not proven.' : m.preview;
  return (
    <li className="row" style={from && { ['--paint' as string]: PAINTS[from.color]?.[1] }} data-paint={from ? true : undefined} data-on={on || undefined} data-unread={unread || undefined} data-code={code || undefined}>
      <button className="open" data-id={m.id} aria-current={on || undefined} onClick={() => open(m)}>
        <Face who={who} trust={sent ? null : m.trust} picture={s.boxes.some((b) => m.mailboxIds[b.id] && b.kind === 'junk') ? null : m.senderPicture} size={40} />
        <span className="text">
          <span className="line"><b className="one from">{sent && 'To '}{who ? called(who) : sent ? 'nobody yet' : called(null)}</b>{many > 1 && p.threads && !words && <span className="many" aria-label={`${many} messages`}>{many}</span>}{unread && <span className="hide">Unread. </span>}<span className="gap" />{code && m.codeExpires && !done ? <Left until={m.codeExpires} /> : <span className="when">{short(m.receivedAt)}</span>}</span>
          <span className="line"><span className="one subject">{mark?.subject ? <Marked text={mark.subject} /> : m.subject || 'No subject'}</span>{account && !code && <span className="account">{account}</span>}</span>
          {(text || mark?.preview) && <span className="one snippet">{mark?.preview ? <Marked text={mark.preview} /> : text}</span>}
          {words && m.hasAttachment && <span className="files"><Icon name="clip" size={15} />Has a file</span>}
        </span>
      </button>
      {code && <Code m={m} done={done} copied={() => { copies.add(m.id); setDone(true); }} />}
    </li>
  );
}

const Bones = () => <div aria-hidden="true">{[[45, 80, 60], [35, 65, 75], [50, 72, 40], [40, 78, 62], [46, 60, 70]].map((w, i) => <div key={i} className="bone" style={{ animationDelay: `${i * 0.12}s` }}><span className="round" /><div>{w.map((x, k) => <span key={k} style={{ width: `${x}%` }} />)}</div></div>)}</div>;

function Empty({ place, add }: { place: Place; add: () => void }) {
  const s = useStore();
  if (s.accounts.length === 0) return <div className="empty"><Strip sign="pause" /><h2>No mail account yet</h2><p>Add one, and its mail shows up here.</p><button className="go" onClick={add}>Add an account</button></div>;
  if ('words' in place) return <div className="empty words"><h2>Nothing matches</h2><p>Try fewer words, or only a part of a word.</p></div>;
  if ('kind' in place && place.kind === 'codes') return <div className="empty"><Strip sign="done" /><h2>No codes right now</h2><p>A sign-in code shows up here for as long as it works.</p></div>;
  const inbox = 'kind' in place && place.kind === 'inbox';
  return <div className="empty"><Strip sign="done" /><h2>{inbox ? 'All done' : 'Nothing here'}</h2><p>{inbox ? 'New mail shows up here by itself.' : 'Messages in this folder show up here.'}</p></div>;
}

export function Bar({ fix }: { fix: (account: number) => void }) {
  const s = useStore(), sick = s.accounts.find((a) => a.trouble);
  if (s.away) return <div className="bar" role="status"><span><b>Offline.</b> New mail comes when the connection is back.</span><button className="txt" onClick={retry}>Try now</button></div>;
  if (sick) {
    const t = { password: 'needs you to sign in again.', server: 'does not answer. Mail keeps trying.', certificate: 'has a certificate that is not valid. Nothing was sent to it.', inside: 'has an address that this server may not open.', mail: 'did not accept something. Mail keeps trying.' }[sick.trouble!] ?? 'has a problem. Mail keeps trying.';
    return <div className="bar bad" role="status"><span><b>{sick.name}</b> {t}</span>{sick.trouble === 'password' && <button className="txt" onClick={() => fix(sick.id)}>Sign in</button>}</div>;
  }
  const new_ = s.accounts.find((a) => !a.fetched);
  if (new_) return <div className="bar" role="status"><span>Getting your mail, newest first{new_.total ? `: ${(new_.here ?? 0).toLocaleString('en-US')} of ${new_.total.toLocaleString('en-US')}` : ''}</span></div>;
  return null;
}

export function Messages({ place, on, open, add, top }: { place: Place; on?: string; open: (m: Mail) => void; add: () => void; top?: ReactNode }) {
  const s = useStore(), key = nameOf(place), l = s.lists.get(key), end = useRef<HTMLDivElement>(null), box = useRef<HTMLDivElement>(null);
  useEffect(() => { void load(place); }, [key, s.lists]);
  useEffect(() => { box.current?.scrollTo(0, 0); }, [key]);
  useEffect(() => {
    if (!end.current || !l?.more) return;
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) void load(place, true); }, { root: box.current, rootMargin: '600px' });
    o.observe(end.current);
    return () => o.disconnect();
  }, [key, l]);
  return (
    <div className="scroll" ref={box}>
      {top}
      {!l?.ready ? <Bones /> : l.trouble ? <div className="empty words"><h2>This did not work</h2><p>{'words' in place && l.trouble === 'invalidArguments' ? 'Mail does not understand this search. Check the word with the colon.' : 'The list could not be opened.'}</p>{!('words' in place) && <button className="txt" onClick={retry}>Try again</button>}</div> : l.ids.length === 0 ? <Empty place={place} add={add} /> :
        <ul className="rows" aria-label="Messages">{l.ids.map((i) => { const m = s.mails.get(i); return m && <Row key={i} m={m} place={place} on={on === m.threadId} open={open} />; })}</ul>}
      <div ref={end} />
    </div>
  );
}
