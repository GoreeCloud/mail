# Planned features

> Everything here is planned. Nothing is built yet. The phase numbers are those in the [roadmap](ROADMAP.md).

**The rule for every feature:** match the best competitor first, then beat it in a way that a test can show. A feature that only matches is not finished.

## Signature features

| Feature | What it does | Phase |
| --- | --- | --- |
| **Codes in the list** | A sign-in code appears in the message list with a copy button. One tap copies it, and the message stays closed. Also in notifications, a widget and a Codes view | 1 to 4 |
| **Held-back codes** | A code is not offered when its sender cannot be proven. Mail says why, and I can still open the message | 1 |
| **Filters you can read** | A filter is a sentence. It shows what it would catch before it is saved, and a whole run can be undone | 3 |
| **Why is this here?** | Every message explains its filter, label, sender check and notification | 3 |
| **Sorting by message, not by sender** | A shop's receipt and its newsletter go to different places, even from the same address | 3 |
| **Sunday delivery** | Newsletters and sales arrive together on the day I choose | 6 |
| **Front desk** | A shared household inbox that shows who is answering what | 6 |

## Reading and finding

| Feature | Learned from | How Mail goes further | Phase |
| --- | --- | --- | --- |
| All inboxes in one list, or one account at a time | Thunderbird, Mailspring, Spark | The same order and unread count on every device | 2 |
| Conversations | Gmail | Can be switched off for one conversation, and a message can be split out | 2 |
| Sender pictures | Gmail, Proton Mail, Spark | A photo, logo or website icon for every proven sender, on every screen. See [below](#sender-pictures) | 2 |
| Search with operators | Gmail | Works offline for stored mail, shows why each result matched, and saves as a live folder | 2 |
| Search inside attachments | Gmail | Runs on my own server | 6 |
| Newsletter view | Gmail, Proton Mail | Shows how often each sender writes and how often I open it, counted only on my server | 3 |
| Priority people | Spark | Uses rules I can see and change, not a hidden score | 3 |
| Split inbox tabs | Superhuman | Mail suggests the tabs. I do not type in addresses one by one | 3 |
| Bundle a noisy sender into one line | HEY | One tap, and it opens in place | 3 |
| Tags, folders inside folders, quick filter bar, message source, calendar invitations | Thunderbird | On the phone and web too | 3 |
| Dark reading, larger text, plain-text view, read aloud, translation when connected | Several | Dark mode never hides a logo or text. The original is one tap away | 2 to 6 |

## Organizing

| Feature | Learned from | How Mail goes further | Phase |
| --- | --- | --- | --- |
| Labels, many on one message | Gmail | Each has a color and a shape. They work on servers that have no labels | 3 |
| Folders, nested | Thunderbird | Any account, with a clear note where a provider works differently | 3 |
| Filters on new and existing mail | Fastmail, Thunderbird | Preview, history and undo | 3 |
| Approve new senders first | HEY, Spark | Optional. A sign-in code from a proven new sender still gets through | 3 |
| Snooze | Gmail, Proton Mail, Mailspring | No limit and no paid plan. Can also wake on a reply or at a place | 3 |
| Pin, star, archive, mute, bulk changes | Gmail, Fastmail | Undo for each one, on every device | 3 |
| Reply later, one after another | HEY | Works with any account | 3 |
| Paper trail: bills, tickets, receipts, parcels | HEY, Gmail | Found with fixed rules, with dates and totals I can export | 6 |
| Swipes, keyboard shortcuts, command palette | Superhuman, Spark | All can be changed. Presets for Gmail and Thunderbird habits | 2 to 4 |

## Arranging the list

Added on December 24, 2026, at the founder's request: “I also want to be able to snooze emails, filter emails, sort emails, group emails, and much more.” The rules for these exist in the [engine](ORGANIZING.md). The screens and everything that acts on mail are still to be built.

| Feature | Learned from | How Mail goes further | Phase |
| --- | --- | --- | --- |
| Sort in nine ways, both directions | [Outlook](https://support.microsoft.com/en-US/Outlook/mail/sort-email-messages-in-outlook), Thunderbird. [Gmail cannot sort](https://clean.email/blog/email-providers/sort-gmail-by-date-subject-name) | On the phone and web too. Each folder remembers its own | 2 |
| Group in eight ways | [Outlook](https://support.microsoft.com/en-us/outlook/group-or-ungroup-messages-in-your-inbox), [Thunderbird](https://support.mozilla.org/en-US/kb/appearance-panel-layout-message-list-card-view-tab) | Any sort with any group. Fold a group, or archive, label or snooze all of it at once | 2 |
| Filter bar above every list | Thunderbird | The same words as in search and saved filters. One tap turns it into a live folder or a rule | 2 |
| Snooze to any time I type | Gmail | Also a whole group or sender, on a reply, at a place, or again and again until it is done | 3 |
| Saved views | Outlook | Filter, sort, group, columns and density under one name, on every device | 3 |
| Waiting for an answer | Mailspring, Superhuman | A list of what I sent that nobody answered, found with rules I can see | 3 |
| One-by-one mode | HEY, Spark | Decide on each message with one key or swipe. Every choice can be undone | 3 |
| Quick steps | Outlook | My own button for several actions, shown before it runs | 3 |
| Color rules | Outlook | With a shape as well, for people who don't see the color | 3 |
| Private note on a message, my own title for it | HEY | Searchable. Never sent when I reply | 3 |
| Merge and split conversations | HEY | Can be undone, and works on every account | 3 |
| Expiry | None found yet | Codes, delivery notices and sales can archive themselves after a time I choose | 3 |
| Quiet hours and important people | Spark | For each account and person, with an exception for codes | 4 |
| Clean up by size, age or sender | Outlook | Shows what would go and how much space it frees, before anything moves | 3 |
| All attachments, all links | HEY | Filter by person, kind and size | 6 |
| Mail to task or calendar | Gmail, Outlook | Into GoreeCloud's own apps, with a link back | 6 |

## Writing and sending

| Feature | Learned from | How Mail goes further | Phase |
| --- | --- | --- | --- |
| Rich text, plain text, signatures, aliases, templates | Mailspring, Thunderbird | Templates have fill-in fields, and are shared with the household when I choose | 3 |
| Undo send, send later | Gmail, Mailspring | Sent by my server, so my device can be off | 3 |
| Remind me if nobody answers | Mailspring, Gmail | Quiet when an answer arrives from another address | 3 |
| Check before sending | Gmail | Missing attachment, wrong account, unusual recipient, and reply-all to many people | 3 |
| Mail merge with a preview | Thunderbird add-ons | Built in, with a daily limit so that it cannot be used for spam | 6 |
| Write together, with private notes | Spark | For shared mailboxes. Notes can never be sent by mistake | 6 |
| Large files as a link | Gmail, Thunderbird | Through GoreeCloud Drive or a service I choose. See [below](#large-files-as-links) | 3 |
| Rewrite with AI, optional | Gmail | Shows every change before I accept it. See [below](#rewriting-with-ai) | 3 |
| Password-protected message with an end date | Proton Mail, Gmail | Opens from my own server. Mail says plainly that a reader can still take a photo | 7 |
| OpenPGP and S/MIME | Proton Mail, Thunderbird, FairEmail | Finds keys, checks them and backs them up without exposing them. Uses proven libraries only | 7 |

## Sender pictures

Added on December 24, 2026: “the profile photos from senders must show their profile photo, icon, or favicon. Like an email from Facebook or Instagram should use their logo.”

[Gmail](https://support.google.com/a/answer/10911320?hl=en) shows logos of companies that publish one with a certificate (the BIMI standard). [Proton Mail](https://proton.me/support/sender-images) shows website icons, but not in its compact list on the web. Mail will use both, everywhere.

**Levels 4 and 5 work,** see [Pictures of senders](SERVICE.md#pictures-of-senders). Levels 1 to 3, icons in SVG and the choice “only my contacts” come later.

Mail takes the first one that exists:

1. The picture I chose for this sender myself.
2. The photo in my contacts. With my permission, also the photo that my mail provider has for that person.
3. The logo a company publishes for its email, with its certificate checked.
4. The icon of the company's own website. Some companies send from another domain than their website. A small list, checked by hand, connects the two.
5. The first letter, always in the same color. A private person at Gmail or Outlook gets a letter too, not the logo of the mail provider.

- **Only for proven senders.** When a sender cannot be proven, Mail shows a warning sign. It never shows a photo or logo there, so a fake message cannot borrow a known one.
- **Private.** My server fetches each picture once for a whole domain, without cookies, and keeps it for a while. It does so when mail arrives, not when I open it, so the sender does not learn what I open. Nothing is sent to a picture service such as Gravatar.
- **Safe.** Pictures have a size limit and are redrawn on the server as plain pictures, so nothing inside them can run. Addresses in private networks are refused.
- **Everywhere:** lists in every spacing, open messages, search, notifications and widgets.
- **My choice:** everyone, only my contacts, or letters only.

## Large files as links

Added on December 24, 2026: “It needs to support sending large files as links via GoreeCloud Drive or other services.”

[Gmail](https://support.google.com/mail/answer/148408?hl=en) turns files over 25 MB into Google Drive links. [Thunderbird](https://support.mozilla.org/en-US/kb/filelink-large-attachments?lang=en-US) needs an add-on for each service. Mail will have it built in, with a choice.

- **Services:** GoreeCloud Drive first. Then OpenCloud and Nextcloud, Send with its encryption, Google Drive, Dropbox and OneDrive. Each person connects their own. None is needed, and none is filled in beforehand. GoreeCloud Drive is not released yet, so OpenCloud comes first in practice.
- **When:** Mail knows the limit of the account I send from and offers a link above it. I can also turn any attachment into a link, or set my own limit.
- **Before sending** I see the service, who can read the file there, the end date and the password, if the service has them. What a service cannot do is shown, not hidden.
- **While sending:** uploads continue after a lost connection. The message waits until its links work.
- **After sending** I can end a link, change its date, or see how often it was opened if the service counts that. Mail adds no tracking of its own.
- **Tidy:** a deleted draft or a send that I undo also removes the file and its link.
- **For the reader:** the file name, size and end date as plain text, so it works in every email app. A password is never put into the same message.
- **Honest limit:** without a password, anyone who has the link can open the file. Mail says so.

## Rewriting with AI

Added on December 24, 2026: “Support email rewrites via AI, optionally.”

[Gmail](https://9to5google.com/2026/01/08/gmail-ai-free-features/) can polish, formalize, elaborate and shorten a draft with Google's AI.

- **Off until I connect it.** A GoreeCloud AI server or my own OpenRouter key, in Settings under AI. Without it, writing works fully and nothing is sent anywhere.
- **Choices:** clearer, shorter, warmer, more formal, only fix mistakes, or my own instruction. For the whole draft or the part I select, in the language it is written in.
- **I decide.** Mail shows each word that changes. Nothing is replaced until I accept it, and one tap brings my text back.
- **Only the draft goes out.** Not the address, the subject, the files or the message I am answering. Mail warns before it sends a text with a sign-in code or a password in it.
- **No invented facts.** Names, dates, amounts and links that the draft does not have are pointed out before I accept.
- **AI never sends** a message by itself.

## Privacy and safety

| Feature | Learned from | How Mail goes further | Phase |
| --- | --- | --- | --- |
| Trackers and remote pictures blocked | Proton Mail | Lists what was blocked in each message | 2 |
| Safe message view | FairEmail | Messages are isolated even when the cleaner misses something | 2 |
| Real link shown before opening | Proton Mail, FairEmail | Look-alike addresses are pointed out | 2 |
| Phishing warnings | Gmail, Proton Mail | Gives the reason, not only a red banner | 2 |
| One-tap unsubscribe | Gmail, Proton Mail | Uses the safe standard only, and checks later that the mail really stopped | 3 |
| Masked addresses | Proton Mail, Fastmail | Plus-addresses and connected alias services first. Unlimited ones of my own need the future mail server | 6, 8 |
| App lock, screenshot setting, remote sign-out | Several | A separate lock for each person on a shared device | 4 |

## For the household

- Any number of people, each with separate sign-in, accounts, settings and storage.
- Shared mailboxes with roles, “I will answer this”, private notes and a warning when two people reply.
- Optional child accounts with approved senders. The child can see the rules.

## Everywhere else

- **Android:** three widgets (Latest code, Inbox, Write), actions in notifications, share menu, tablet and foldable layouts.
- **Linux:** tray, notifications with a copy button, `mailto` links, offline use, multiple windows.
- **Web and PWA:** installable, works offline for recent mail, web push, and full keyboard use.
- **Moving in:** import from another account, MBOX and EML, plus Gmail filters and Thunderbird tags. The first import is a rehearsal that changes nothing.
- **Moving out:** export everything in open formats at any time.
- **For power users:** command line, JMAP, Sieve, signed webhooks, themes, and small add-ons with limited permissions.
- **In every GoreeCloud app:** grouped and searchable settings, support center, bug reports, feature requests, version details, About, changelog and known issues.

## Optional AI

Beside rewriting: summaries, draft replies, questions about my mail, to-do suggestions and filters written from a sentence. All of it is off until I connect my own GoreeCloud AI server or an OpenRouter key. Everything above works without it. AI can never send, delete, forward or open a link by itself.

## Left out on purpose

| Not included | Why |
| --- | --- |
| Hidden read receipts and link tracking, as sold by Mailspring and Superhuman | They spy on the person I write to. Mail blocks the same trick. An open request for a receipt, which the reader can refuse, is allowed |
| Paid plans, limits that lift for money, and ads | Against my rules |
| Hidden importance scores | I must be able to see why something was sorted |

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.5 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T01:46:56+00:00 |
