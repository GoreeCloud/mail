// The pages before somebody is in. SPDX-License-Identifier: Apache-2.0
import { useState, type ReactNode } from 'react';
import { Many, ManySmall, Step, type Sign } from './art';
import { Logo } from './icons';
import { retry } from './store';

export const signIn = () => { location.assign(`/in?to=${encodeURIComponent(location.pathname)}`); };
// A form and not a request, because the way out leads over the pages of the sign-in service.
export function signOut(): void {
  try { sessionStorage.setItem('mail.out', '1'); } catch { /* Then the page only asks to sign in. */ }
  const f = document.createElement('form');
  f.method = 'post';
  f.action = '/out';
  document.body.append(f);
  f.submit();
}

const WHY: Record<string, { sign: Sign; title: string; text: string; button: string; go: () => void }> = {
  stopped: { sign: 'pause', title: 'You are not signed in yet', text: 'The sign-in ended before it was finished. Nothing has changed.', button: 'Try again', go: signIn },
  'no-access': { sign: 'lock', title: 'This account has no Mail', text: 'Ask the person who runs your GoreeCloud to add Mail.', button: 'Use another account', go: signOut },
  'no-answer': { sign: 'wrong', title: 'GoreeCloud Identity does not answer', text: 'Your mail is safe. Check your connection, or try again in a minute.', button: 'Try again', go: signIn },
  broken: { sign: 'wrong', title: 'Mail does not work right now', text: 'Your mail is safe. Try again in a minute.', button: 'Try again', go: retry },
  expired: { sign: 'time', title: 'Please sign in again', text: 'You were away for a while. Your mail is still here.', button: 'Sign in with GoreeCloud', go: signIn },
  out: { sign: 'done', title: 'You are signed out', text: 'Your mail and codes were removed from this device.', button: 'Sign in with GoreeCloud', go: signIn },
};
function Go({ children, go }: { children: ReactNode; go: () => void }) {
  const [on, set] = useState(false);
  return <button className="go big" onClick={() => { set(true); go(); setTimeout(() => set(false), 8000); }}>{on && go === signIn ? 'Opening GoreeCloud Identity' : children}{on && <span className="dot" aria-hidden="true" />}</button>;
}
export function Door({ why }: { why: string }) {
  const w = WHY[why];
  if (w) return (
    <div className="door step"><div className="picture"><Step sign={w.sign} /></div><main><Logo size={56} /><div><h1>{w.title}</h1><p>{w.text}</p></div><Go go={w.go}>{w.button}</Go></main></div>
  );
  return (
    <div className="door"><div className="picture"><Many /><ManySmall /></div>
      <main><div className="name"><Logo size={84} /><h1>Mail that gets<br />to the point</h1></div><p>All your email in one inbox: Gmail, Outlook or any other address.</p><Go go={signIn}>Sign in with GoreeCloud</Go><p className="fine">Everyone signs in with their own GoreeCloud account. Nobody else sees your inbox.</p></main></div>
  );
}
export const Waiting = ({ away }: { away: boolean }) => (
  <div className="door step"><div className="picture"><Step sign={away ? 'wrong' : 'wait'} /></div><main><Logo size={56} /><div role="status"><h1>{away ? 'You are offline' : 'Opening your mail'}</h1><p>{away ? 'Mail opens by itself when the connection is back.' : 'One moment.'}</p></div>{away && <Go go={retry}>Try again</Go>}</main></div>
);
