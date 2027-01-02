// Pictures of senders. They come from the own service, stay in memory only, and go when somebody signs out. SPDX-License-Identifier: Apache-2.0
import { useSyncExternalStore } from 'react';
import * as api from './api';

const all = new Map<string, string>(), told = new Set<() => void>(), MOST = 2000;
function tell(): void { for (const f of told) f(); }
function get(mark: string): void {
  if (all.has(mark)) return;
  // Nothing stands for "on its way" or "not there", and then the letter stays.
  all.set(mark, '');
  if (all.size > MOST) { const [old, url] = all.entries().next().value!; all.delete(old); if (url) URL.revokeObjectURL(url); }
  api.picture(mark).then((b) => { if (all.has(mark)) { all.set(mark, URL.createObjectURL(b)); tell(); } }, () => { setTimeout(() => { if (all.get(mark) === '') all.delete(mark); }, 60000); });
}
export function forget(): void { for (const url of all.values()) if (url) URL.revokeObjectURL(url); all.clear(); tell(); }
const listen = (f: () => void) => { told.add(f); return () => { told.delete(f); }; };
export function usePicture(mark: string | null | undefined): string {
  const url = useSyncExternalStore(listen, () => (mark ? all.get(mark) ?? '' : ''));
  if (mark && !all.has(mark)) queueMicrotask(() => get(mark));
  return url;
}
