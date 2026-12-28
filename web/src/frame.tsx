// Shows the HTML of a message in a frame of its own. SPDX-License-Identifier: Apache-2.0
//
// The frame may not run programs, send forms or open anything in this window. What goes in was built again by clean.ts, piece by piece,
// and never as text that the browser reads a second time.
import { useEffect, useMemo, useRef, useState } from 'react';
import * as api from './api';
import type { Part } from './api';
import { clean } from './clean';

const PICTURE = /^image\/(png|jpe?g|gif|webp|bmp|avif)$/i;
const BASE = `html,body{margin:0;padding:0;background:transparent}html{overflow:hidden}body{font:16.5px/1.6 Inter,system-ui,sans-serif;color:#131A33;overflow-wrap:anywhere;width:100%}img{max-width:100%;height:auto}a[href]{color:#2340D9}pre{white-space:pre-wrap}table{max-width:none}blockquote{margin:0 0 0 2px;padding-left:14px;border-left:3px solid #DCE1EF}p:first-child{margin-top:0}p:last-child{margin-bottom:0}body:not(.open) [data-quoted]{display:none!important}`;
const DARK = 'body{color:#EEF1FF}a[href]{color:#9DB0FF}blockquote{border-color:#2A3260}';

export function Html({ html, files, links, dark, zoom, title, said }: { html: string; files: Part[]; links: boolean; dark: boolean; zoom: number; title: string; said: (pictures: number, cut: boolean) => void }) {
  const box = useRef<HTMLDivElement>(null), [open, setOpen] = useState(false), frame = useRef<HTMLIFrameElement | null>(null);
  const c = useMemo(() => clean(html, { links, own: (cid) => files.some((f) => f.cid === cid && f.blobId && PICTURE.test(f.type)) }), [html, files, links]);
  const sheet = !c.plain;
  useEffect(() => said(c.pictures, c.cut), [c]);
  useEffect(() => {
    const f = document.createElement('iframe'), made: string[] = [];
    let gone = false, watch: ResizeObserver | undefined;
    f.setAttribute('sandbox', 'allow-same-origin allow-popups allow-popups-to-escape-sandbox');
    f.title = title;
    f.srcdoc = '<!doctype html><html><head><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src blob: data:; style-src \'none\'; form-action \'none\'; base-uri \'none\'"></head><body></body></html>';
    f.addEventListener('load', () => {
      const d = f.contentDocument, w = f.contentWindow as (Window & typeof globalThis) | null;
      if (!d || !w || gone) return;
      const base = new w.CSSStyleSheet(), own = new w.CSSStyleSheet();
      base.replaceSync(BASE + (dark && !sheet ? DARK : ''));
      try { own.replaceSync(c.styles); } catch { /* It is shown without. */ }
      d.adoptedStyleSheets = [base, own];
      d.body.append(d.importNode(c.nodes, true));
      let was = '';
      const seen = () => `${f.clientWidth} ${Math.ceil(d.body.getBoundingClientRect().height)}`;
      const fit = () => {
        if (seen() === was) return;
        d.body.style.zoom = '1';
        const wide = d.documentElement.scrollWidth, room = f.clientWidth;
        // A letter that was made for a wide screen gets smaller, as far as it can still be read.
        const small = room > 0 ? Math.max(0.6, room / wide) : 1;
        d.body.style.zoom = wide > room + 1 ? String(small) : '1';
        d.documentElement.style.overflowX = wide * small > room + 1 ? 'auto' : '';
        f.style.height = `${Math.min(200000, Math.ceil(d.body.getBoundingClientRect().height) + (d.documentElement.style.overflowX ? 14 : 0))}px`;
        was = seen();
      };
      fit();
      watch = new ResizeObserver(fit);
      watch.observe(f);
      watch.observe(d.body);
      // Pictures that came inside the message are only fetched now. They are copies of `c`, in the same order.
      const places = [...c.own].flatMap(([cid, l]) => l.map((i) => [cid, i] as const)), all = [...c.nodes.querySelectorAll('img')], here = [...d.body.querySelectorAll('img')];
      for (const cid of c.own.keys()) {
        const p = files.find((x) => x.cid === cid)!;
        void api.bytes(p.blobId!).then((b) => {
          if (gone) return;
          const url = URL.createObjectURL(new Blob([b], { type: p.type }));
          made.push(url);
          for (const [k, i] of places) if (k === cid) here[all.indexOf(i)]!.src = url;
        }).catch(() => { /* Its words stand there. */ });
      }
    });
    frame.current = f;
    box.current!.replaceChildren(f);
    return () => { gone = true; watch?.disconnect(); for (const u of made) URL.revokeObjectURL(u); f.remove(); };
  }, [c, dark, title, zoom]);
  useEffect(() => { frame.current?.contentDocument?.body?.classList.toggle('open', open); });
  return <><div className={sheet ? 'html sheet' : 'html'} ref={box} />{c.quoted && <button className="txt" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'Hide earlier messages' : 'Show earlier messages'}</button>}</>;
}
