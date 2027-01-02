//! What the service gets to know about a message, as JSON. The reading itself is done by mail-parser.
//! SPDX-License-Identifier: Apache-2.0
use mail_parser::{AddressList, DecodeProblems, MessageParser, MessagePart, MessageRef, PartFlags, PartKind, PartRole, TextList};
use std::fmt::{Display, Write};

/// The most text and the most HTML that is handed on, in bytes. More is cut, and the answer says so.
const TEXT: usize = 5_000_000;
/// The most that one name, subject or address may have, and the most entries in a list.
const SHORT: usize = 10_000;
const LIST: usize = 2_000;
/// Bytes of the first words of a message, for the list.
const PREVIEW: usize = 400;

fn parser() -> MessageParser {
    MessageParser::new().max_depth(64).max_parts(10_000).max_headers(20_000).max_header_size(1 << 20).max_header_values(50_000)
}

/// Writes JSON. A text never ends in the middle of a letter, and holds no zero byte, because PostgreSQL takes none.
struct Json { out: String, cut: bool }
impl Json {
    fn text(&mut self, t: &str, most: usize) {
        let mut end = t.len().min(most);
        while !t.is_char_boundary(end) { end -= 1 }
        self.cut |= end < t.len();
        self.out.push('"');
        for c in t[..end].chars() {
            match c {
                '"' => self.out.push_str("\\\""),
                '\\' => self.out.push_str("\\\\"),
                '\n' => self.out.push_str("\\n"),
                '\0' => self.out.push('\u{fffd}'),
                c if c < ' ' || c == '\u{7f}' => { let _ = write!(self.out, "\\u{:04x}", c as u32); }
                c => self.out.push(c),
            }
        }
        self.out.push('"');
    }
    fn name(&mut self, name: &str) {
        if !self.out.ends_with(['{', '[']) { self.out.push(',') }
        if !name.is_empty() { let _ = write!(self.out, "\"{name}\":"); }
    }
    fn maybe(&mut self, name: &str, t: Option<&str>, most: usize) {
        self.name(name);
        match t { Some(t) => self.text(t, most), None => self.out.push_str("null") }
    }
    fn plain(&mut self, name: &str, v: impl Display) {
        self.name(name);
        let _ = write!(self.out, "{v}");
    }
    fn list<T>(&mut self, name: &str, all: impl Iterator<Item = T>, mut each: impl FnMut(&mut Json, T)) {
        self.name(name);
        self.out.push('[');
        for (i, x) in all.enumerate() {
            if i == LIST { self.cut = true; break }
            each(self, x);
        }
        self.out.push(']');
    }
    fn texts(&mut self, name: &str, l: Option<TextList<'_>>) {
        self.list(name, l.into_iter().flat_map(|l| l.iter()), |j, t| j.maybe("", Some(t), SHORT));
    }
    fn people(&mut self, name: &str, l: Option<AddressList<'_>>) {
        self.list(name, l.into_iter().flat_map(|l| l.mailboxes()), |j, m| {
            j.name("");
            j.out.push('{');
            j.maybe("name", m.name(), SHORT);
            j.maybe("address", m.address(), SHORT);
            j.out.push('}');
        });
    }
}

/// All text of one kind. The library also names HTML in place of a missing text, and the other way round. Each goes only where it belongs.
fn body(m: &MessageRef<'_>, html: bool, bad: &mut DecodeProblems) -> String {
    let parts: Vec<_> = if html { m.html_body().collect() } else { m.text_body().collect() };
    let mut all = String::new();
    for p in parts {
        if all.len() > TEXT { break }
        if !matches!((p.kind(), html), (PartKind::Text, false) | (PartKind::Html, true)) { continue }
        if !all.is_empty() { all.push_str(if html { "\n<hr>\n" } else { "\n\n" }) }
        if p.decoded_len() > TEXT {
            // Only the beginning is read. All of it could take many times the memory. One byte more than is wanted shows that there was more.
            all.push_str(&p.text_prefix_bytes(TEXT + 4).unwrap_or_default());
            continue;
        }
        let Some((t, problems)) = p.text_checked() else { continue };
        *bad |= problems;
        all.push_str(&t);
    }
    all
}

/// Everything that is not shown as text: files, pictures inside the message, and parts that the rules of mail would leave out.
/// Nothing in a message stays hidden.
fn files<'m>(m: &MessageRef<'m>) -> impl Iterator<Item = MessagePart<'m>> {
    m.parts().filter(|p| matches!(p.role(), PartRole::Attachment | PartRole::MediaBody | PartRole::Dropped))
}

pub fn read(raw: &[u8]) -> String {
    let Some(m) = parser().parse(raw) else { return "{\"error\":\"empty\"}".into() };
    let root = m.root();
    let mut j = Json { out: String::from("{"), cut: false };
    j.maybe("subject", root.subject(), SHORT);
    let date = root.date().filter(|d| d.is_valid());
    j.maybe("date", date.map(|d| d.to_rfc3339()).as_deref(), SHORT);
    j.plain("time", date.map_or("null".into(), |d| d.to_timestamp().to_string()));
    j.maybe("message_id", root.message_id(), SHORT);
    j.texts("in_reply_to", root.in_reply_to());
    j.texts("references", root.references());
    j.maybe("thread_name", root.thread_name(), SHORT);
    // More than one `From` field, or more than one address in it, is a way to show somebody else than who was checked.
    j.plain("from_fields", root.all_from().count());
    j.people("from", root.from());
    // The website of the one sender. With more than one, nobody knows whose picture it would be.
    let one = root.from().filter(|_| root.all_from().count() == 1).and_then(|l| { let mut all = l.mailboxes(); let first = all.next()?; all.next().is_none().then_some(first) });
    j.maybe("home", one.and_then(|m| crate::picture::home(m.address()?)).as_deref(), SHORT);
    j.people("sender", root.sender());
    j.people("reply_to", root.reply_to());
    j.people("to", root.to());
    j.people("cc", root.cc());
    j.people("bcc", root.bcc());
    j.people("list_id", root.list_id());
    j.people("list_unsubscribe", root.list_unsubscribe());
    j.plain("one_click", root.headers().get("List-Unsubscribe-Post").is_some_and(|h| h.raw_value().trim_ascii().eq_ignore_ascii_case(b"List-Unsubscribe=One-Click")));
    // The service keeps the message itself, and takes the head from it by this number.
    j.plain("head", root.root_part().offset_body());

    let mut bad = DecodeProblems::default();
    let text = body(&root, false, &mut bad);
    let html = body(&root, true, &mut bad);
    j.maybe("text", (!text.is_empty()).then_some(text.as_str()), TEXT);
    j.maybe("html", (!html.is_empty()).then_some(html.as_str()), TEXT);
    // These two only repeat what is there already, so cutting them loses nothing.
    let cut = j.cut;
    j.maybe("html_text", (!html.is_empty()).then(|| mail_parser::html_to_text(&html)).as_deref(), TEXT);
    j.maybe("preview", root.body_preview(PREVIEW).as_deref(), PREVIEW);
    j.cut = cut;
    j.list("attachments", files(&root), |j, p| {
        j.name("");
        j.out.push('{');
        j.plain("part", p.id());
        j.maybe("name", p.attachment_name(), SHORT);
        let kind = p.content_type().map(|t| format!("{}/{}", t.ctype(), t.subtype().unwrap_or("")).to_ascii_lowercase());
        j.maybe("type", kind.as_deref(), SHORT);
        j.plain("size", p.decoded_len());
        j.plain("inline", p.is_inline());
        j.maybe("content_id", p.content_id(), SHORT);
        j.out.push('}');
    });

    // What was not read, or not read well. The app says so.
    let mut missing: Vec<&str> = Vec::new();
    let mut damaged = !bad.is_empty();
    for p in m.parts() {
        let f = p.flags();
        for (flag, word) in [(PartFlags::HEADER_LIMIT, "headers"), (PartFlags::LIMIT_REACHED, "parts"), (PartFlags::NESTING_LIMIT, "nesting")] {
            if f.contains(flag) && !missing.contains(&word) { missing.push(word) }
        }
        damaged |= f.intersects(PartFlags::MISSING_DELIMITER | PartFlags::FALLBACK_DELIMITER | PartFlags::UNTERMINATED | PartFlags::NO_BLANK_LINE);
    }
    if j.cut { missing.push("length") }
    j.list("missing", missing.into_iter(), |j, w| j.maybe("", Some(w), SHORT));
    j.plain("damaged", damaged);
    j.out.push('}');
    j.out
}

/// The decoded bytes of an attachment, by the number that `read` gave.
pub fn part(raw: &[u8], number: u32) -> Option<Vec<u8>> {
    let m = parser().parse(raw)?;
    let p = files(&m.root()).find(|p| p.id() == number)?;
    Some(p.decoded().into_owned())
}
