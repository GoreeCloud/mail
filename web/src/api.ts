// Talks to the service: who is signed in, the accounts, and mail over JMAP (RFC 8620, RFC 8621). SPDX-License-Identifier: Apache-2.0

export interface Person { name: string | null; email: string }
// `guide` is how far somebody is: 0 new, 1 past the first account, 2 past the setup, 3 past the tips too.
export interface Me { name: string; email: string | null; guide: number }
export interface Account { id: number; name: string; address: string; host: string; login: string; trouble: string | null; fetched: string | null; color: number; total: number | null; here: number | null }
export type Found = { kind: 'google' | 'microsoft' | 'unknown' } | { kind: 'password'; host: string; port: number }
export interface New { address: string; host: string; port: number; login: string; password: string; name: string; color: number; days: number }
export interface Session { id: string; here: boolean; since: string; seen: string }
export interface Box { id: string; name: string; parentId: string | null; kind: Kind | null; unreadThreads: number; totalThreads: number; account: string }
export type Kind = 'inbox' | 'drafts' | 'sent' | 'archive' | 'junk' | 'trash' | 'all' | 'flagged';
export interface Mail {
  id: string; threadId: string; mailboxIds: Record<string, true>; keywords: Record<string, true>; receivedAt: string; from: Person[] | null; to: Person[] | null; subject: string | null; preview: string; hasAttachment: boolean;
  account: string; trust: 'proven' | 'unproven' | 'failed' | 'unchecked' | null; code: string | null; codeExpires: string | null; codeHeld: boolean; codeSite: string | null; senderPicture: string | null; isNewsletter: boolean; trouble: string | null;
}
export interface Part { partId: string; blobId: string | null; size: number; name: string | null; type: string; disposition: string | null; cid: string | null }
export interface Whole extends Mail { cc: Person[] | null; trustReason: string | null; isWhole: boolean; missing: string[] | null; isDamaged: boolean; attachments: Part[]; bodyValues: Record<string, { value: string; isTruncated: boolean }> }

export const CARD = ['id', 'threadId', 'mailboxIds', 'keywords', 'receivedAt', 'from', 'to', 'subject', 'preview', 'hasAttachment', 'account', 'trust', 'code', 'codeExpires', 'codeHeld', 'codeSite', 'senderPicture', 'isNewsletter', 'trouble'];
export const WHOLE = [...CARD, 'cc', 'trustReason', 'isWhole', 'missing', 'isDamaged', 'attachments', 'bodyValues'];

export class Away extends Error { constructor() { super('no connection'); } }
export class SignedOut extends Error { constructor() { super('signed out'); } }
export class Refused extends Error { constructor(readonly why: string) { super(why); } }

async function send(path: string, method = 'GET', body?: unknown): Promise<Response> {
  let r: Response;
  try {
    r = await fetch(path, { method, credentials: 'same-origin', cache: 'no-store', redirect: 'error', ...(body === undefined ? {} : { body: JSON.stringify(body), headers: { 'Content-Type': 'application/json' } }) });
  } catch { throw new Away(); }
  if (r.status === 401) throw new SignedOut();
  // The program in front of the service answers for it while it is away.
  if (r.status === 502 || r.status === 503 || r.status === 504) throw new Away();
  return r;
}
async function read<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const r = await send(path, method, body);
  const j = await r.json().catch(() => null) as { error?: string } | null;
  if (!r.ok || j === null) throw new Refused(j?.error ?? `status ${r.status}`);
  return j as T;
}
export const me = () => read<Me>('/api/me');
export const accounts = () => read<Account[]>('/api/accounts');
export const servers = (address: string) => read<Found>('/api/servers', 'POST', { address });
// The service signs in once before it keeps anything.
export const addAccount = (a: New) => read<Account>('/api/accounts', 'POST', { ...a, try: true });
export const guide = (step: number) => read('/api/guide', 'POST', { step });
export const newPassword = (id: number, password: string) => read(`/api/accounts/${id}/password`, 'POST', { password });
export const removeAccount = (id: number) => read(`/api/accounts/${id}`, 'DELETE');
export const sessions = () => read<Session[]>('/api/sessions');
export const endSession = (id: string) => read(`/api/sessions/${encodeURIComponent(id)}`, 'DELETE');
export const file = (blob: string, name: string) => `/api/blob/all/${encodeURIComponent(blob)}?name=${encodeURIComponent(name)}`;
export async function bytes(blob: string): Promise<ArrayBuffer> { const r = await send(`/api/blob/all/${encodeURIComponent(blob)}`); if (!r.ok) throw new Refused(`status ${r.status}`); return r.arrayBuffer(); }

export async function picture(mark: string): Promise<Blob> { const r = await send(`/api/picture/${encodeURIComponent(mark)}`); if (!r.ok || r.headers.get('Content-Type') !== 'image/png') throw new Refused(`status ${r.status}`); return r.blob(); }

export type Ask = [name: string, args: Record<string, unknown>];
export async function jmap(...asks: Ask[]): Promise<Record<string, any>[]> {
  const r = await read<{ methodResponses: [string, Record<string, any>, string][] }>('/api/jmap', 'POST', { using: ['urn:ietf:params:jmap:core', 'urn:ietf:params:jmap:mail', 'urn:goreecloud:mail'], methodCalls: asks.map(([n, a], i) => [n, a, String(i)]) });
  return r.methodResponses.map(([n, a]) => { if (n === 'error') throw new Refused(String(a.type)); return a; });
}
// The service counts days such as `newer_than:7d` by the reader's own clock.
export const clock = () => -new Date().getTimezoneOffset();
