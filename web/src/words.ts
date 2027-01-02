// How times, sizes, names and codes are written. SPDX-License-Identifier: Apache-2.0
import type { Person } from './api';

const language = () => (navigator.language.startsWith('en') ? navigator.language : 'en-US');
const day = (d: Date) => Math.floor((d.getTime() - d.getTimezoneOffset() * 60000) / 86400000);

export function short(at: string, now = new Date()): string {
  const d = new Date(at), gone = day(now) - day(d);
  if (gone === 0) return d.toLocaleTimeString(language(), { hour: 'numeric', minute: '2-digit' });
  if (gone === 1) return 'Yesterday';
  if (gone > 1 && gone < 7) return d.toLocaleDateString(language(), { weekday: 'long' });
  return d.toLocaleDateString(language(), { month: 'short', day: 'numeric', ...(d.getFullYear() === now.getFullYear() ? {} : { year: 'numeric' }) });
}
export const long = (at: string) => new Date(at).toLocaleString(language(), { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' });

export function size(n: number): string {
  if (n < 1000) return `${n} bytes`;
  const k = n / 1000;
  return k < 1000 ? `${Math.round(k)} KB` : `${(k / 1000).toFixed(k < 10000 ? 1 : 0)} MB`;
}
export const some = (n: number, one: string, many = one + 's') => `${n.toLocaleString(language())} ${n === 1 ? one : many}`;

export const called = (p?: Person | null) => p?.name?.trim() || p?.email || 'Unknown sender';
export const first = (p?: Person | null) => { const n = called(p); return n.includes('@') || n.includes(',') ? n : n.split(/\s+/)[0]!; };
export function letter(p?: Person | null): string {
  const c = [...called(p).replace(/^[^\p{L}\p{N}]+/u, '')][0];
  return (c ?? '?').toUpperCase();
}
// The same address always gets the same color.
const COLORS = ['#2F5BD3', '#0F6E84', '#1F6B49', '#8A5A00', '#A83264', '#6A3590', '#36507A', '#9A4A12'];
export function color(p?: Person | null): string {
  let h = 0x811c9dc5;
  for (const c of (p?.email ?? '').toLowerCase()) h = Math.imul(h ^ c.charCodeAt(0), 0x01000193);
  return COLORS[((h ^ (h >>> 15)) >>> 0) % COLORS.length]!;
}

// The colors that somebody can give an account. The service keeps their number.
export const PAINTS = [['Blue', '#2F55F0'], ['Pink', '#A83264'], ['Green', '#1C7A5C'], ['Orange', '#A34E12'], ['Violet', '#7A3E9D']] as const;

// Easier to read in two halves. What gets copied never has the gap.
export function halves(code: string): string {
  return /^[A-Za-z0-9]{6,8}$/.test(code) ? `${code.slice(0, code.length >> 1)} ${code.slice(code.length >> 1)}` : code;
}
export function left(until: string, now: number): { text: string; soon: boolean; over: boolean } {
  const s = Math.ceil((Date.parse(until) - now) / 1000);
  if (s <= 0) return { text: 'Expired', soon: false, over: true };
  if (s < 60) return { text: `${s} s left`, soon: true, over: false };
  const m = Math.round(s / 60);
  return { text: m < 100 ? `${m} min left` : `${Math.round(m / 60)} h left`, soon: m <= 3, over: false };
}
