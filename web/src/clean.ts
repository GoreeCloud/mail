// Makes the HTML of a message safe to look at. SPDX-License-Identifier: Apache-2.0
//
// Every message counts as hostile. Nothing of it is taken over as it is: it is read in a document that does nothing, and then built again
// from a short list of harmless elements, attributes and styles. The result goes into a frame that can't run any program, and the rules
// of the page forbid the browser to fetch anything for it from outside. So one mistake in here is not enough to do harm.

export interface Clean { nodes: DocumentFragment; styles: string; pictures: number; own: Map<string, HTMLImageElement[]>; quoted: boolean; plain: boolean; cut: boolean }

const KEEP = new Set('a abbr address b bdi bdo big blockquote br caption center cite code col colgroup dd del dfn div dl dt em figcaption figure font h1 h2 h3 h4 h5 h6 hr i img ins kbd li mark ol p pre q s samp small span strike strong sub sup table tbody td tfoot th thead time tr tt u ul var wbr'.split(' '));
const BLOCK = new Set('article aside body details footer form header main nav section summary fieldset'.split(' '));
const DROP = new Set('script style head title template iframe frame frameset noframes object embed applet param audio video source track canvas svg math input select textarea option datalist meter progress output link meta base map area dialog portal slot plaintext xmp noembed'.split(' '));
const PLAIN = new Set('align valign dir lang title nowrap'.split(' '));
const NUMBERS = new Set('width height border cellpadding cellspacing colspan rowspan start size hspace vspace'.split(' '));
const COLORS = new Set(['bgcolor', 'color']);
const NODES = 60000, DEEP = 200, STYLES = 300000;
// Written into links to follow people around. A page works without them.
const FOLLOW = /^(utm_\w+|fbclid|gclid|dclid|msclkid|mc_eid|mc_cid|_hsenc|_hsmi|mkt_tok|igshid|yclid|vero_id|oly_enc_id|oly_anon_id)$/i;

export function address(href: string): string | null {
  let u: URL;
  try { u = new URL(href.trim()); } catch { return null; }
  if (u.protocol === 'mailto:' || u.protocol === 'tel:') return u.href;
  if (u.protocol !== 'https:' && u.protocol !== 'http:' || !u.hostname || u.username || u.password) return null;
  for (const k of [...u.searchParams.keys()]) if (FOLLOW.test(k)) u.searchParams.delete(k);
  return u.href;
}
// Turns a link into one that opens outside and does not say where somebody comes from.
export function link(a: HTMLAnchorElement, href: string): void {
  a.href = href;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.referrerPolicy = 'no-referrer';
}

// Anything that could load something, cover the page, or move.
const BAD = /url\(|image\(|image-set|cross-fade|element\(|paint\(|src\(|expression|attr\(|\\|javascript:|@import|\d[dsl]?v(h|b|min|max)\b/i;
const NEVER = /^(animation|transition|behavior|-moz-binding|position|inset|top$|left$|right$|bottom$|z-index|cursor|content|filter|backdrop|mask|clip|will-change|contain|scroll|overscroll|pointer-events|user-select|-webkit-user|--)/i;
export function tidy(from: CSSStyleDeclaration, to: CSSStyleDeclaration): void {
  for (let i = 0; i < from.length; i++) {
    const name = from[i]!, value = from.getPropertyValue(name);
    if (!NEVER.test(name) && value.length < 2000 && !BAD.test(value)) to.setProperty(name, value, from.getPropertyPriority(name));
  }
}
function rules(list: CSSRuleList, probe: () => CSSStyleDeclaration, deep = 0): string {
  let out = '';
  for (const r of list) {
    if (r instanceof CSSStyleRule) {
      const to = probe();
      tidy(r.style, to);
      if (to.length && r.selectorText.length < 2000 && !/:(visited|has|target)/i.test(r.selectorText)) out += `${r.selectorText}{${to.cssText}}`;
    } else if (r instanceof CSSMediaRule && deep < 3 && !/prefers-color-scheme/i.test(r.conditionText)) out += `@media ${r.conditionText}{${rules(r.cssRules, probe, deep + 1)}}`;
    if (out.length > STYLES) break;
  }
  return out;
}

// Browsers need minutes for a message that is thousands of boxes deep, and nobody writes one by accident. Of that, only the words are shown.
const ALONE = new Set('area base br col embed hr img input link meta param source track wbr p li dd dt td th tr thead tbody tfoot option'.split(' '));
function read(html: string): { page: Document; cut: boolean } {
  let deep = 0, cut = false;
  for (const m of html.matchAll(/<(\/?)([a-z][a-z0-9]*)/gi)) {
    if (ALONE.has(m[2]!.toLowerCase())) continue;
    if (!m[1]) deep++; else if (deep) deep--;
    if (deep > 3000) { cut = true; break; }
  }
  const page = new DOMParser().parseFromString(cut ? '' : html, 'text/html');
  if (cut) page.body.textContent = html.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  return { page, cut };
}

// `links` says whether links may lead anywhere, and `own` finds the pictures that came inside the message.
export function clean(html: string, how: { links: boolean; own: (cid: string) => boolean }): Clean {
  const { page: from, cut } = read(html), to = document.implementation.createHTMLDocument('');
  const nodes = to.createDocumentFragment(), own = new Map<string, HTMLImageElement[]>();
  let count = 0, pictures = 0, quoted = false, plain = true;
  const spare = to.createElement('p'), probe = () => { spare.removeAttribute('style'); return spare.style; };

  let css = '';
  for (const e of from.querySelectorAll('style')) if (css.length < STYLES) css += `${e.textContent ?? ''}\n`;
  let styles = '';
  if (css.trim()) { try { const sheet = new CSSStyleSheet(); sheet.replaceSync(css.slice(0, STYLES)); styles = rules(sheet.cssRules, probe); } catch { /* Then it is shown without. */ } }
  if (/(^|[;{\s])(background|color)/i.test(styles)) plain = false;

  const image = (e: Element): Node | null => {
    const src = (e.getAttribute('src') ?? '').trim(), alt = (e.getAttribute('alt') ?? '').trim();
    const cid = /^cid:/i.test(src) ? decode(src.slice(4)) : '', inside = /^data:image\/(png|gif|jpeg|webp);base64,[A-Za-z0-9+/=\s]+$/i.test(src);
    if (inside || cid && how.own(cid)) {
      const i = to.createElement('img');
      i.alt = alt;
      i.decoding = 'async';
      if (inside) i.src = src; else own.set(cid, [...(own.get(cid) ?? []), i]);
      return i;
    }
    if (/^(https?:)?\/\//i.test(src)) pictures++;
    // What a picture says is shown in its place. Tiny ones only want to know who looks.
    return alt ? to.createTextNode(alt) : null;
  };
  const attributes = (e: Element, n: HTMLElement): void => {
    for (const { name, value } of e.attributes) {
      if (PLAIN.has(name) && value.length < 500 || NUMBERS.has(name) && /^\s*\d{1,5}(\.\d+)?%?\s*$/.test(value) || COLORS.has(name) && /^#?[\w]{1,30}$/.test(value.trim())) n.setAttribute(name, value);
      else if (name === 'class' && styles && value.length < 1000) n.className = value;
      else if (name === 'face' && /^[\w\s,'"-]{1,200}$/.test(value)) n.setAttribute(name, value);
      if (COLORS.has(name)) plain = false;
    }
    const style = e.getAttribute('style');
    if (style && style.length < 20000) {
      const p = to.createElement('p');
      p.style.cssText = style;
      tidy(p.style, n.style);
      if (n.style.color || n.style.backgroundColor) plain = false;
    }
  };
  const walk = (list: NodeList, into: Node, deep: number): void => {
    for (const c of list) {
      if (++count > NODES) return;
      if (c.nodeType === Node.TEXT_NODE) { into.appendChild(to.createTextNode(c.nodeValue ?? '')); continue; }
      if (c.nodeType !== Node.ELEMENT_NODE) continue;
      const e = c as Element, tag = e.localName;
      if (DROP.has(tag) || e.namespaceURI !== 'http://www.w3.org/1999/xhtml') continue;
      if (tag === 'img') { const i = image(e); if (i) { if (i.nodeType === Node.ELEMENT_NODE) { attributes(e, i as HTMLElement); plain = false; } into.appendChild(i); } continue; }
      if (tag === 'table') plain = false;
      const name = KEEP.has(tag) ? tag : BLOCK.has(tag) ? 'div' : '';
      if (!name || deep > DEEP) { walk(e.childNodes, into, deep); continue; }
      const n = to.createElement(name);
      attributes(e, n);
      if (tag === 'a') { const href = how.links ? address(e.getAttribute('href') ?? '') : null; if (href) link(n as HTMLAnchorElement, href); }
      if (deep < 12 && (tag === 'blockquote' && (e.getAttribute('type') === 'cite' || e.classList.contains('gmail_quote')) || e.classList.contains('gmail_quote') || e.classList.contains('protonmail_quote') || e.classList.contains('moz-cite-prefix') || e.id === 'appendonsend' || e.id === 'divRplyFwdMsg')) { n.setAttribute('data-quoted', ''); quoted = true; }
      into.appendChild(n);
      walk(e.childNodes, n, deep + 1);
    }
  };
  // The page of the message itself can have a color or a width, too.
  const all = to.createElement('div');
  attributes(from.body, all);
  nodes.append(all);
  walk(from.body.childNodes, all, 0);
  // Somebody who only forwards or quotes something wants it to be seen.
  if (quoted && !said(nodes)) { for (const e of nodes.querySelectorAll('[data-quoted]')) e.removeAttribute('data-quoted'); quoted = false; }
  return { nodes, styles, pictures, own, quoted, plain, cut: cut || count > NODES };
}
function said(n: Node): boolean {
  for (const c of n.childNodes) {
    if (c.nodeType === Node.TEXT_NODE && (c.nodeValue ?? '').trim() !== '') return true;
    if (c.nodeType === Node.ELEMENT_NODE && !(c as Element).hasAttribute('data-quoted') && ((c as Element).localName === 'img' || said(c))) return true;
  }
  return false;
}
function decode(t: string): string { try { return decodeURIComponent(t); } catch { return t; } }

// Only the words of a message, for one that nobody should look at any closer.
export function flat(html: string): string {
  let out = '';
  const walk = (list: NodeList, deep: number): void => {
    for (const c of list) {
      if (c.nodeType === Node.TEXT_NODE) out += (c.nodeValue ?? '').replace(/\s+/g, ' ');
      if (c.nodeType !== Node.ELEMENT_NODE || DROP.has((c as Element).localName) || deep > DEEP) continue;
      const line = /^(address|article|blockquote|br|center|dd|div|dl|dt|footer|form|h[1-6]|header|hr|li|main|ol|p|pre|section|table|tr|ul)$/.test((c as Element).localName);
      if (line) out += '\n';
      walk(c.childNodes, deep + 1);
      if (line) out += '\n';
    }
  };
  walk(read(html).page.body.childNodes, 0);
  return out.replace(/ *\n */g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

// Plain text, with the addresses in it as links, and what is quoted from before apart from the rest.
export type Piece = { text: string; href?: string };
export function pieces(text: string, links: boolean): Piece[] {
  if (!links) return [{ text }];
  const out: Piece[] = [];
  let at = 0;
  for (const m of text.matchAll(/\b(?:https?:\/\/|www\.)[^\s<>"'`\u201c\u201d]{2,2000}/gi)) {
    let t = m[0].replace(/[.,;:!?*_~]+$/, '');
    while (/[)\]}]$/.test(t) && count(t, t.at(-1)!) > count(t, { ')': '(', ']': '[', '}': '{' }[t.at(-1)!]!)) t = t.slice(0, -1);
    const href = address(/^www\./i.test(t) ? `https://${t}` : t);
    if (!href) continue;
    if (m.index > at) out.push({ text: text.slice(at, m.index) });
    out.push({ text: t, href });
    at = m.index + t.length;
  }
  if (at < text.length) out.push({ text: text.slice(at) });
  return out;
}
const count = (t: string, c: string) => t.split(c).length - 1;
export function parts(text: string): { own: string; quoted: string } {
  const lines = text.replace(/\r\n?/g, '\n').split('\n');
  let end = lines.length;
  while (end > 0 && lines[end - 1]!.trim() === '') end--;
  let from = end;
  while (from > 0 && (/^\s*>/.test(lines[from - 1]!) || lines[from - 1]!.trim() === '')) from--;
  if (from === end || !lines.slice(from, end).some((l) => /^\s*>/.test(l))) return { own: lines.join('\n').trimEnd(), quoted: '' };
  // The line above it, such as "On Monday, Ada wrote:". It can be broken in two.
  if (from > 0 && /:\s*$/.test(lines[from - 1]!)) { from--; if (from > 0 && !/^(on|am|le|el|il|op)\b/i.test(lines[from]!) && /^(on|am|le|el|il|op)\b/i.test(lines[from - 1]!)) from--; }
  const own = lines.slice(0, from).join('\n').trimEnd();
  return own === '' ? { own: lines.join('\n').trimEnd(), quoted: '' } : { own, quoted: lines.slice(from, end).join('\n').trim() };
}
