//! Pictures of senders: finds the icons that a website names, and draws a picture again, so that nothing of the original is left
//! but what it looks like. SPDX-License-Identifier: Apache-2.0
use image::{ImageFormat, ImageReader, Limits, Rgba, RgbaImage, imageops};
use std::fmt::Write;
use std::io::Cursor;

/// The finished picture, in points. Mail shows at most half of that, so it stays sharp.
const SIDE: u32 = 128;
/// What has no full square is put into the middle of a round place, and has to fit in there.
const INNER: u32 = 86;
/// Smaller ones look worse than a letter.
const SMALLEST: u32 = 32;
const WIDEST: u32 = 4096;
/// A page names its icons at its start.
const PAGE: usize = 1_000_000;
const ICONS: usize = 6;

/// The website domain of an address: `news.shop.co.uk` belongs to `shop.co.uk`, and `ada.github.io` only to itself.
pub fn home(address: &str) -> Option<String> {
    let domain = address.rsplit_once('@')?.1.to_ascii_lowercase();
    let fine = domain.len() <= 253 && domain.split('.').all(|p| !p.is_empty() && p.len() <= 63 && !p.starts_with('-') && !p.ends_with('-') && p.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-'));
    let last = domain.rsplit('.').next()?.as_bytes().first()?;
    if !fine || !last.is_ascii_alphabetic() { return None }
    psl::domain_str(&domain).map(str::to_owned)
}

/// One tag of a page, as its name and what stands in it.
fn attributes(mut t: &str) -> Vec<(String, String)> {
    let mut all = Vec::new();
    loop {
        t = t.trim_start_matches(|c: char| c.is_ascii_whitespace() || c == '/');
        let end = t.find(|c: char| c.is_ascii_whitespace() || c == '=' || c == '/').unwrap_or(t.len());
        if end == 0 && t.is_empty() || all.len() == 50 { return all }
        // A sign that belongs to nothing.
        if end == 0 { t = &t[1..]; continue }
        let name = t[..end].to_ascii_lowercase();
        t = t[end..].trim_start();
        let mut value = "";
        if let Some(rest) = t.strip_prefix('=') {
            let rest = rest.trim_start();
            let (v, after) = match rest.chars().next() {
                Some(q @ ('"' | '\'')) => rest[1..].split_once(q).unwrap_or((&rest[1..], "")),
                _ => rest.split_at(rest.find(|c: char| c.is_ascii_whitespace()).unwrap_or(rest.len())),
            };
            (value, t) = (v, after);
        }
        all.push((name, value.replace("&amp;", "&").trim().to_owned()));
    }
}
/// Where a tag ends. A `>` between quotes does not count.
fn tag_end(t: &str) -> Option<usize> {
    let mut quote = None;
    for (i, b) in t.bytes().enumerate() {
        match (quote, b) {
            (None, b'>') => return Some(i),
            (None, b'"' | b'\'') => quote = Some(b),
            (Some(q), b) if q == b => quote = None,
            _ => {}
        }
    }
    None
}
fn starts(t: &str, word: &str) -> bool { t.len() >= word.len() && t.as_bytes()[..word.len()].eq_ignore_ascii_case(word.as_bytes()) }

/// The icons that a page names, the best one first, and what its addresses are relative to. As JSON.
pub fn icons(raw: &[u8]) -> String {
    let page = String::from_utf8_lossy(&raw[..raw.len().min(PAGE)]);
    let (mut rest, mut base, mut found) = (&page[..], String::new(), Vec::new());
    while let Some(at) = rest.find('<') {
        rest = &rest[at + 1..];
        // What stands in these is no page.
        let skip = if rest.starts_with("!--") { "-->" } else if starts(rest, "script") { "</script" } else if starts(rest, "style") { "</style" } else { "" };
        if !skip.is_empty() {
            let Some(end) = rest.as_bytes().windows(skip.len()).position(|w| w.eq_ignore_ascii_case(skip.as_bytes())) else { break };
            // Every sign of these words is plain, so nothing is cut in the middle of a letter.
            rest = &rest[end + skip.len()..];
            continue;
        }
        if starts(rest, "body") { break }
        let (link, own) = (starts(rest, "link"), starts(rest, "base"));
        if !link && !own { continue }
        let Some(end) = tag_end(rest) else { break };
        let all = attributes(&rest[4..end]);
        rest = &rest[end..];
        let get = |n: &str| all.iter().find(|(k, _)| k == n).map_or("", |(_, v)| v.as_str());
        let href = get("href");
        if href.is_empty() || href.len() > 2000 || href.chars().any(|c| c <= ' ' || c == '\u{7f}') { continue }
        if own {
            if base.is_empty() { base = href.to_owned() }
            continue;
        }
        let rel = get("rel").to_ascii_lowercase();
        let apple = rel.split_ascii_whitespace().any(|w| w == "apple-touch-icon" || w == "apple-touch-icon-precomposed");
        if !apple && !rel.split_ascii_whitespace().any(|w| w == "icon") { continue }
        // Drawings are left out: reading them needs far more than reading points.
        if get("type").contains("svg") || href.split(['?', '#']).next().is_some_and(|p| p.to_ascii_lowercase().ends_with(".svg")) || starts(href, "data:") { continue }
        let size = get("sizes").split_ascii_whitespace().filter_map(|s| s.split(['x', 'X']).next()?.parse::<u32>().ok()).max();
        let size = size.unwrap_or(if apple { 180 } else { SMALLEST });
        if size < SMALLEST { continue }
        found.push((size.min(256), apple, href.to_owned()));
        if found.len() == 100 { break }
    }
    found.sort_by_key(|(size, apple, _)| std::cmp::Reverse((*size, *apple)));
    let mut out = String::from("{\"base\":");
    let text = |out: &mut String, t: &str| {
        out.push('"');
        for c in t.chars() { match c { '"' | '\\' => { out.push('\\'); out.push(c) } c if c < ' ' => { let _ = write!(out, "\\u{:04x}", c as u32); } c => out.push(c) } }
        out.push('"');
    };
    text(&mut out, &base);
    out.push_str(",\"icons\":[");
    for (i, (_, _, href)) in found.iter().take(ICONS).enumerate() {
        if i > 0 { out.push(',') }
        text(&mut out, href);
    }
    out.push_str("]}");
    out
}

/// Draws a picture again, as a square of plain points. None if it is no picture, or one that nobody could recognize.
pub fn draw(raw: &[u8]) -> Option<Vec<u8>> {
    let mut from = ImageReader::new(Cursor::new(raw)).with_guessed_format().ok()?;
    if !matches!(from.format()?, ImageFormat::Png | ImageFormat::Jpeg | ImageFormat::Gif | ImageFormat::WebP | ImageFormat::Ico | ImageFormat::Bmp) { return None }
    let mut most = Limits::default();
    (most.max_image_width, most.max_image_height, most.max_alloc) = (Some(WIDEST), Some(WIDEST), Some(80_000_000));
    from.limits(most);
    let mut i = from.decode().ok()?.into_rgba8();
    let (w, h) = i.dimensions();
    if w < SMALLEST || h < SMALLEST || w > WIDEST || h > WIDEST { return None }
    // Whether it fills its square is seen at the edge.
    let square = w.abs_diff(h) * 20 <= w.max(h) && [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w / 2, 0), (w / 2, h - 1), (0, h / 2), (w - 1, h / 2)].iter().all(|(x, y)| i.get_pixel(*x, *y)[3] > 250);
    let (mut light, mut seen) = (0u64, 0u64);
    for p in i.pixels_mut() {
        let a = u32::from(p[3]);
        if a > 127 {
            seen += 1;
            light += u64::from(p[0]) * 3 + u64::from(p[1]) * 6 + u64::from(p[2]);
        }
        // A color that is not seen must not shine through at the edge when the picture gets smaller.
        for c in 0..3 { p[c] = (u32::from(p[c]) * a / 255) as u8 }
    }
    // Less than a fiftieth of it can be seen.
    if seen * 50 < u64::from(w) * u64::from(h) { return None }
    // A white sign needs something dark behind it. This is the dark blue of Mail.
    let back = if square || light / seen < 2200 { [255, 255, 255, 255] } else { [20, 32, 90, 255] };
    let mut out = RgbaImage::from_pixel(SIDE, SIDE, Rgba(back));
    let small = if square { imageops::resize(&i, SIDE, SIDE, imageops::FilterType::Lanczos3) } else {
        let most = w.max(h);
        imageops::resize(&i, (w * INNER / most).max(1), (h * INNER / most).max(1), imageops::FilterType::Lanczos3)
    };
    drop(i);
    let (x0, y0) = ((SIDE - small.width()) / 2, (SIDE - small.height()) / 2);
    for (x, y, p) in small.enumerate_pixels() {
        let under = out.get_pixel_mut(x0 + x, y0 + y);
        let rest = 255 - u32::from(p[3]);
        for c in 0..3 { under[c] = (u32::from(p[c]) + u32::from(under[c]) * rest / 255).min(255) as u8 }
    }
    let mut data = Vec::new();
    image::DynamicImage::ImageRgba8(out).into_rgb8().write_to(&mut Cursor::new(&mut data), ImageFormat::Png).ok()?;
    Some(data)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn homes() {
        for (address, want) in [("a@shop.example", Some("shop.example")), ("a@News.Mail.Shop.example", Some("shop.example")), ("a@mail.shop.co.uk", Some("shop.co.uk")), ("a@ada.github.io", Some("ada.github.io")), ("a@x.ada.github.io", Some("ada.github.io")),
            ("a@github.io", None), ("a@co.uk", None), ("a@example", None), ("a@127.0.0.1", None), ("a@[::1]", None), ("a@-x.example", None), ("a@x..example", None), ("a@shop.example.", None), ("a@shop.example/x", None), ("shop.example", None), ("", None), ("a@b@shop.example", Some("shop.example"))] {
            assert_eq!(home(address).as_deref(), want, "{address}");
        }
    }
    #[test]
    fn pages() {
        let page = r#"<html><head><!-- <link rel=icon href=/no1> --><script>"<link rel=icon href=/no2>"</script><STYLE>a</STYLE><base href="/start/"><link rel="shortcut icon" href='/a.ico'><LINK REL=icon sizes="16x16 192x192" HREF=/b.png?x=1&amp;y=2><link rel="apple-touch-icon" href="c>.png"/><link rel="mask-icon" href="/no3.svg"><link rel=icon type="image/svg+xml" href="/no4"><link rel=icon href="/no5.SVG#x"><link rel=icon sizes=16x16 href=/no6><link rel=icon href="data:image/png,x"><link rel=stylesheet href=/no7></head><body><link rel=icon href=/no8>"#;
        assert_eq!(icons(page.as_bytes()), r#"{"base":"/start/","icons":["/b.png?x=1&y=2","c>.png","/a.ico"]}"#);
        for odd in ["", "<", "<link", "<link rel=icon href=", "<link rel=icon href=\"/a", "<script>", "<!--", "<link =\"x\" rel", "é<link é=é>", "<link rel='icon' href='/é\"\\.png'>"] { let _ = icons(odd.as_bytes()); }
        assert_eq!(icons("<link rel=icon href='/é\"\\.png'>".as_bytes()), "{\"base\":\"\",\"icons\":[\"/é\\\"\\\\.png\"]}");
    }
}
