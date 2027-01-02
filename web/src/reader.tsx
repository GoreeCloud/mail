// A conversation: older messages fold to one line each. SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import * as api from './api';
import type { Mail, Person, Whole } from './api';
import { Code, Face, Left } from './bits';
import { flat, link, parts, pieces } from './clean';
import { Html } from './frame';
import { Icon } from './icons';
import { usePrefs } from './prefs';
import { open, useStore, whole } from './store';
import { called, first, long, short, size, some } from './words';

const names = (l: Person[] | null) => (l ?? []).map(called).join(', ');
function trust(m: Mail, off: boolean, pictures: number): string {
  const seen = pictures ? `${some(pictures, 'picture')} from the web ${pictures === 1 ? 'is' : 'are'} off.` : '';
  if (m.trust === 'proven') return `Sender proven. ${seen || 'No trackers were loaded.'}`;
  if (m.trust === 'failed' || m.trust === 'unproven') return `Sender not proven. Links are off${m.codeHeld ? ', and the code is held back' : ''}. ${seen}`;
  return `${off ? 'Links are off. ' : ''}This mail server does not say who really sent it. ${seen}`;
}
function Text({ text, links }: { text: string; links: boolean }) {
  const p = parts(text), [old, setOld] = useState(false);
  const show = (t: string) => pieces(t, links).map((x, i) => (x.href ? <a key={i} ref={(a) => { if (a) link(a, x.href!); }}>{x.text}</a> : x.text));
  return <><div className="plain">{show(p.own)}</div>{p.quoted && <button className="txt" aria-expanded={old} onClick={() => setOld(!old)}>{old ? 'Hide earlier messages' : 'Show earlier messages'}</button>}{old && <div className="plain quoted">{show(p.quoted)}</div>}</>;
}
function Files({ m }: { m: Whole }) {
  const l = m.attachments.filter((f) => !(f.cid && f.disposition === 'inline' && f.type.startsWith('image/')));
  if (!l.length) return null;
  return <ul className="attached" aria-label="Files">{l.map((f) => { const name = f.name || `File ${f.partId}`; return <li key={f.partId}>{f.blobId ? <a href={api.file(f.blobId, name)} download={name}><Icon name="file" size={22} /><span><b>{name}</b><span className="soft">{size(f.size)}</span></span></a> : <span><Icon name="file" size={22} />{name}</span>}</li>; })}</ul>;
}
function Inside({ m, dark, junk }: { m: Whole; dark: boolean; junk: boolean }) {
  const p = usePrefs(), [seen, setSeen] = useState({ pictures: 0, cut: false }), links = !junk && m.trust !== 'failed' && m.trust !== 'unproven', html = m.bodyValues.html?.value, text = m.bodyValues.text?.value;
  const said = useCallback((pictures: number, cut: boolean) => setSeen({ pictures, cut }), []);
  const [copied, setCopied] = useState(false), use = html && !(junk && text), zoom = { normal: 1, large: 1.13, larger: 1.27, small: 0.9 }[p.text];
  return <>
    <div className={links ? 'trust' : 'trust low'}><Icon name={m.trust === 'proven' ? 'proven' : 'junk'} size={18} /><span>{junk ? 'Shown as plain text. Pictures, links and codes are off.' : trust(m, !links, seen.pictures)}</span></div>
    {p.codes && m.code && !junk && <div className="found"><Code m={m} done={copied} copied={() => setCopied(true)} />{m.codeExpires && <Left until={m.codeExpires} />}</div>}
    {(!m.isWhole || m.missing || seen.cut || Object.values(m.bodyValues).some((v) => v.isTruncated)) && <p className="note">{m.isWhole ? 'A part of this message is missing here. It is too long, or built in an unusual way.' : 'This message is very large, so only its beginning is here.'}</p>}
    {m.isDamaged && <p className="note">Some letters of this message were damaged on the way.</p>}
    {junk ? <Text text={text || flat(html ?? '')} links={false} /> : use ? <Html html={html} files={m.attachments} links={links} dark={dark} zoom={zoom} title={`Message from ${called(m.from?.[0])}`} said={said} /> : text ? <Text text={text} links={links} /> : <p className="soft">This message has no text.</p>}
    <Files m={m} />
  </>;
}
function One({ m, full, thread, alone, dark, start }: { m: Mail; full?: Whole; thread: string; alone: boolean; dark: boolean; start: boolean }) {
  const [on, set] = useState(start), [wrong, setWrong] = useState(''), [more, setMore] = useState(false), s = useStore();
  const junk = s.boxes.some((b) => m.mailboxIds[b.id] && b.kind === 'junk'), sent = s.boxes.some((b) => m.mailboxIds[b.id] && b.kind === 'sent'), who = m.from?.[0], name = sent ? 'You' : called(who);
  const get = () => { setWrong(''); void whole(thread, m.id).then(setWrong); };
  useEffect(() => { if (on && !full && !s.away) get(); }, [on, full, s.away]);
  const head = <><Face who={who} trust={sent ? null : m.trust} picture={junk ? null : m.senderPicture} size={alone ? 44 : 34} />{alone || on ? <span className="who"><b className="one">{name}</b><span className="one soft">{who?.email}</span></span> : <><b className="name">{name}</b><span className="one soft">{m.preview}</span></>}<span className="when">{short(m.receivedAt)}</span></>;
  return (
    <article className={on ? 'mail on' : 'mail'}>
      {alone ? <div className="head">{head}</div> : <h3><button className="head" aria-expanded={on} onClick={() => set(!on)}>{head}</button></h3>}
      {on && <div className="inside">
        <button className="to" aria-expanded={more} onClick={() => setMore(!more)}><span className="one">To {names(m.to) || 'nobody named'}</span><Icon name="down" size={16} /></button>
        {more && <dl className="more"><dt>From</dt><dd>{who ? `${who.name ? `${who.name} ` : ''}<${who.email}>` : 'Unknown'}</dd><dt>To</dt><dd>{(m.to ?? []).map((p) => p.email).join(', ') || 'Nobody named'}</dd>{full?.cc && <><dt>Copy to</dt><dd>{full.cc.map((p) => p.email).join(', ')}</dd></>}<dt>Came</dt><dd>{long(m.receivedAt)}</dd><dt>Whole message</dt><dd><a href={api.file(m.id, 'message.eml')} download="message.eml">Save it as it came</a></dd></dl>}
        {full ? <Inside m={full} dark={dark} junk={junk} /> : wrong && wrong !== 'away' ? <p className="note">{wrong === 'gone' ? 'This message is not there any more.' : 'This message can’t be opened right now.'} {wrong !== 'gone' && <button className="txt" onClick={get}>Try again</button>}</p> : s.away ? <p className="soft">This message opens when the connection is back.</p> : <div className="bone lone" aria-label="Opening"><div><span style={{ width: '80%' }} /><span style={{ width: '64%' }} /><span style={{ width: '71%' }} /></div></div>}
      </div>}
    </article>
  );
}
export function Reader({ thread, dark, back }: { thread: string; dark: boolean; back?: () => void }) {
  const s = useStore(), t = s.talks.get(thread), [all, setAll] = useState(0), title = useRef<HTMLHeadingElement>(null);
  useEffect(() => { setAll(0); void open(thread); }, [thread]);
  // On a phone, this is a new page. Somebody who does not see it has to hear that.
  useLayoutEffect(() => { if (back) title.current?.focus(); }, [thread, !t]);
  const mails = (t?.ids ?? []).map((i) => s.mails.get(i)).filter((m): m is Mail => !!m), last = mails.at(-1), alone = mails.length === 1;
  const subject = (mails[0] ?? last)?.subject || 'No subject', others = [...new Set(mails.map((m) => m.from?.[0]).filter((p): p is Person => !!p && !s.accounts.some((a) => a.address.toLowerCase() === p.email.toLowerCase())).map(first))];
  return (
    <section className="reader" aria-label="Message">
      {back && <header className="tools"><button className="round" aria-label="Back" onClick={back}><Icon name="back" size={22} /></button></header>}
      {!t && s.away && <div className="nothing"><h2>You are offline</h2><p>This opens when the connection is back.</p></div>}
      {t?.trouble && !mails.length ? <div className="nothing"><h2>{t.trouble === 'gone' ? 'This is not there any more' : 'This did not open'}</h2><p>{t.trouble === 'gone' ? 'It was moved or deleted somewhere else.' : 'Try it again in a minute.'}</p></div> : last && (
        <div className="scroll" key={thread}>
          <div className="talk">
            <div className="title"><h2 ref={title} tabIndex={-1}>{subject}</h2>{!alone && <><span className="soft">{some(mails.length, 'message')}{others.length ? ` with ${others.slice(0, 3).join(', ')}` : ''}</span><button className="txt" onClick={() => setAll(all > 0 ? -1 : 1)}>{all > 0 ? 'Close all' : 'Open all'}</button></>}</div>
            {mails.map((m) => <One key={`${m.id} ${all}`} m={m} full={t?.mails.get(m.id)} thread={thread} alone={alone} dark={dark} start={all > 0 || (all === 0 && (m === last || !m.keywords.$seen)) || alone} />)}
          </div>
        </div>
      )}
    </section>
  );
}
