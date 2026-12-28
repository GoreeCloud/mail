// The picture of Mail: many dim messages, and the few that count. All people in it are invented. SPDX-License-Identifier: Apache-2.0
import type { ReactNode } from 'react';

const WIDTHS = [[85, 158], [76, 170], [100, 139], [75, 128], [71, 171], [105, 157], [118, 127], [84, 186], [104, 166], [87, 142], [76, 153], [83, 123], [111, 153], [87, 144], [80, 159], [88, 200], [116, 167], [75, 197], [91, 205], [94, 184], [85, 142], [85, 180], [87, 131], [105, 158], [70, 157], [106, 159], [118, 185], [82, 172], [97, 196], [88, 175], [98, 140], [84, 159], [86, 125], [75, 125], [99, 200]] as const;
function Rows({ w, h, from }: { w: number; h: number; from: number }) {
  const out: ReactNode[] = [];
  for (let y = from, row = 0; y < h; y += 88, row++) for (let x = row % 2 ? -168 : -20; x < w; x += 330) {
    const [a, b] = WIDTHS[out.length % WIDTHS.length]!;
    out.push(<g key={out.length} transform={`translate(${x} ${y})`}><rect width="306" height="70" rx="22" fill="#19266A" /><circle cx="38" cy="35" r="18" fill="#24338A" /><rect x="68" y="20" width={a} height="11" rx="5.5" fill="#2C3D98" /><rect x="68" y="40" width={b} height="11" rx="5.5" fill="#24338A" /></g>);
  }
  return <>{out}</>;
}
const Card = ({ x, y, w }: { x: number; y: number; w: number }) => <><rect x={x} y={y + 10} width={w} height="94" rx="28" fill="#050A24" opacity=".4" /><rect x={x} y={y} width={w} height="94" rx="28" fill="#FFFFFF" /></>;
const Body = ({ skin, shirt }: { skin: string; shirt: string }) => <><path d="M7 50c0-11 7-15.5 17-15.500S41 39 41 50z" fill={shirt} /><path d="M20 27h8v7.500a4 4 0 0 1-8 0z" fill={skin} /><path d="M20 30.500c2.500 2 5.500 2 8 0v2c-2.500 2-5.500 2-8 0z" fill="#000000" opacity=".14" /><path d="M15.500 19.500a8.500 9 0 0 1 17 0v2.500a8.500 9.500 0 0 1-17 0z" fill={skin} /></>;
const Look = () => <><circle cx="20.3" cy="21" r="1.15" fill="#1B1A22" /><circle cx="27.7" cy="21" r="1.15" fill="#1B1A22" /><path d="M21 25.800c1.800 1.700 4.200 1.700 6 0" fill="none" stroke="#1B1A22" strokeWidth="1.2" strokeLinecap="round" /></>;
const Maya = () => <><rect width="48" height="48" fill="#F3B7C6" /><path d="M12 36V19a12 12 0 0 1 24 0V36z" fill="#2B1A18" /><Body skin="#C98B66" shirt="#A83264" /><path d="M15 22c0-9 3-12 9-12s9 3 9 12c-1.500-4-4-6-6-7-3 3-8 4-12 7z" fill="#2B1A18" /><Look /></>;
const Ada = () => <><rect width="48" height="48" fill="#F6C58F" />{[[15, 20], [14, 26], [17, 14], [24, 11], [31, 14], [33, 20], [34, 26]].map(([x, y]) => <circle key={x} cx={x} cy={y} r="6" fill="#1E1412" />)}<Body skin="#7A4A32" shirt="#9A4A12" /><path d="M15.500 20c0-7 4-9.500 8.500-9.500s8.500 2.500 8.500 9.500c-3-1.500-4-3.500-5-5-3 2.500-7 4-12 5z" fill="#1E1412" /><Look /></>;
const North = () => <><rect width="48" height="48" fill="#0F6E84" /><path d="M24 9l6.500 15h-13z" fill="#FFFFFF" /><path d="M24 39l6.500-15h-13z" fill="#7FD0DF" /></>;
function Message({ x, y, w, who, name, text, code, id }: { x: number; y: number; w: number; who: ReactNode; name: string; text: string; code?: number; id: string }) {
  return <g><Card x={x} y={y} w={w} /><g transform={`translate(${x + 23} ${y + 26}) scale(.875)`}><clipPath id={id}><circle cx="24" cy="24" r="24" /></clipPath><g clipPath={`url(#${id})`}>{who}</g></g>
    <text x={x + 78} y={y + 43} fontSize="17" fontWeight="700" fill="#131A33">{name}</text><text x={x + 78} y={y + 65} fontSize="15.5" fill="#4A5475">{text}</text>
    {code !== undefined && <g transform={`translate(${code} ${y + 30})`}><rect width="112" height="34" rx="10" fill="#EDF1FF" stroke="#BCC9FB" /><text className="mono" x="11" y="22.5" fontSize="16" fontWeight="700" letterSpacing=".3" fill="#14205A">482 913</text><g transform="translate(87 9.5) scale(.68)" fill="none" stroke="#2340D9" strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round"><path d="M9 9h11v11H9zM5 15H4V4h11v1" /></g></g>}</g>;
}
export const Many = () => (
  <svg className="art wide" viewBox="0 0 900 860" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><Rows w={900} h={860} from={14} />
    <Message id="a1" x={190} y={190} w={390} who={<Maya />} name="Maya Reed" text="Who is bringing the pie?" /><Message id="a2" x={340} y={366} w={440} who={<North />} name="Northpass" text="Your sign-in code" code={648} /><Message id="a3" x={150} y={630} w={380} who={<Ada />} name="Ada Okafor" text="Re: Fence quote" /></svg>
);
export const ManySmall = () => (
  <svg className="art small" viewBox="0 0 390 500" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><Rows w={390} h={500} from={-30} />
    <Message id="b1" x={24} y={58} w={304} who={<Maya />} name="Maya Reed" text="Who is bringing the pie?" /><Message id="b2" x={44} y={234} w={322} who={<North />} name="Northpass" text="Sign-in code" code={234} /><Message id="b3" x={24} y={382} w={270} who={<Ada />} name="Ada Okafor" text="Re: Fence quote" /></svg>
);

const SIGNS = {
  wait: ['#2340D9', <g fill="#FFFFFF" stroke="none" key="s"><circle className="dt" cx="-9" r="3.5" /><circle className="dt d2" r="3.5" /><circle className="dt d3" cx="9" r="3.5" /></g>], pause: ['#8A5A00', <path key="s" d="M-4.500 -7V7M4.500 -7V7" />], lock: ['#A83264', <g key="s"><rect x="-8" y="-2" width="16" height="11" rx="3" /><path d="M-5 -2V-5a5 5 0 0 1 10 0V-2" /></g>],
  wrong: ['#B3321B', <path key="s" d="M0 -9V2M0 8.500V9" />], time: ['#36507A', <g key="s"><circle r="9.5" /><path d="M0 -5V0.500L4 3" /></g>], done: ['#0E7554', <path key="s" d="M-8 0.500l5 5L8 -6" />],
} as const;
export type Sign = keyof typeof SIGNS;
function One({ x, y, w, sign }: { x: number; y: number; w: number; sign: Sign }) {
  const [color, shape] = SIGNS[sign];
  return <><Card x={x} y={y} w={w} /><circle cx={x + 48} cy={y + 47} r="24" fill={color} /><g transform={`translate(${x + 48} ${y + 47})`} fill="none" stroke="#FFFFFF" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">{shape}</g><rect x={x + 88} y={y + 29} width="92" height="13" rx="6.5" fill="#B9C4EA" /><rect x={x + 88} y={y + 52} width="136" height="13" rx="6.5" fill="#DCE2F5" /></>;
}
export const Step = ({ sign }: { sign: Sign }) => <svg className="art" viewBox="0 0 560 520" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><Rows w={560} h={520} from={-52} /><One x={154} y={212} w={252} sign={sign} /></svg>;
export const Strip = ({ sign }: { sign: Sign }) => <div className="strip"><svg className="art" viewBox="0 0 480 230" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><Rows w={480} h={230} from={-20} /><One x={112} y={68} w={256} sign={sign} /></svg></div>;
