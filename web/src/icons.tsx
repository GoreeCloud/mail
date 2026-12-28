// The icons of the approved drawings. SPDX-License-Identifier: Apache-2.0
const D = {
  inbox: 'M3 13l3-8h12l3 8v6H3zM3 13h5l1.500 3h5L16 13h5', codes: 'M4 5h16v14H4zM8 12h.01M12 12h.01M16 12h.01', starred: 'M12 3l2.700 5.600 6.100.8-4.500 4.200 1.100 6.100L12 16.800 6.600 19.700l1.100-6.100L3.200 9.400l6.100-.8z', sent: 'M4 11l16-7-5 16-4-7zM11 13l4-4',
  drafts: 'M4 20l1-5L16 4l4 4L9 19z', archive: 'M3 5h18v4H3zM5 9v10h14V9M10 13h4', folder: 'M3 6h6l2 3h10v10H3z', junk: 'M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM12 8v5M12 16v.5', trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4', close: 'M6 6l12 12M18 6L6 18', back: 'M15 5l-7 7 7 7', next: 'M9 5l7 7-7 7', down: 'M7 10l5 5 5-5', copy: 'M9 9h11v11H9zM5 15H4V4h11v1', done: 'M4 12l5 5L20 6', over: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4l3 2',
  proven: 'M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM8.500 12l2.500 2.500 4.500-5', file: 'M6 3h8l4 4v14H6zM14 3v4h4', clip: 'M20 11l-8.500 8.500a5 5 0 0 1-7-7L13 4a3.500 3.500 0 0 1 5 5l-8.500 8.500a2 2 0 0 1-3-3L14 7',
} as const;
export type Name = keyof typeof D;
export const Icon = ({ name, size = 20, width = 2, fill = false }: { name: Name; size?: number; width?: number; fill?: boolean }) => (
  <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill={fill ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={D[name]} /></svg>
);
// The official icon, as in GoreeCloud/brand-assets.
export const Logo = ({ size }: { size: number }) => (
  <svg className="icon" width={size} height={size} viewBox="0 0 128 128" role="img" aria-label="GoreeCloud Mail"><rect x="4" y="4" width="120" height="120" rx="30" fill="#3D5BFF" /><rect x="18" y="34" width="92" height="64" rx="13" fill="#FFFFFF" /><path d="M18 47Q18 34 31 34H97Q110 34 110 47L71 75Q64 80 57 75Z" fill="#C9D4FF" /><circle cx="64" cy="73" r="18" fill="#E8472B" stroke="#3D5BFF" strokeWidth="6" /><path d="M56 73l6 6 10-11" fill="none" stroke="#FFFFFF" strokeWidth="5.5" strokeLinecap="round" strokeLinejoin="round" /></svg>
);
