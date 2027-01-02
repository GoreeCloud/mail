// What somebody likes. It stays in this browser and says nothing about any mail. SPDX-License-Identifier: Apache-2.0
import { useSyncExternalStore } from 'react';

export interface Prefs { theme: 'auto' | 'light' | 'dark'; space: 'comfortable' | 'compact' | 'tight'; text: 'normal' | 'large' | 'larger' | 'small'; glass: boolean; codes: boolean; threads: boolean; keys: boolean; pictures: 'all' | 'letters' }
const usual: Prefs = { theme: 'auto', space: 'comfortable', text: 'normal', glass: true, codes: true, threads: true, keys: true, pictures: 'all' };
const KEY = 'mail.prefs';

function read(): Prefs {
  try {
    const was = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Record<string, unknown>, out = { ...usual } as Record<string, unknown>;
    for (const k of Object.keys(usual)) if (typeof was[k] === typeof out[k]) out[k] = was[k];
    return out as unknown as Prefs;
  } catch { return usual; }
}
let now = read();
const told = new Set<() => void>();
export const prefs = () => now;
export function change(next: Partial<Prefs>): void {
  now = { ...now, ...next };
  try { localStorage.setItem(KEY, JSON.stringify(now)); } catch { /* It then counts until the page is closed. */ }
  for (const f of told) f();
}
export const onPrefs = (f: () => void) => { told.add(f); return () => { told.delete(f); }; };
export const usePrefs = () => useSyncExternalStore(onPrefs, prefs);
