# Competitive objectives

**My direction, December 24, 2026:** “I want features and capabilities similar to Gmail, proton mail, Thunderbird Mail, mailspring, spark email, and more.” and “Always surpass competitors.”

> These are targets. No comparison test has been run, because nothing is built. I will say that Mail beats a competitor only when a dated test shows it.

## How a feature passes

1. **Match:** it does what the best competitor's version does.
2. **Surpass:** it beats that version on at least one measured point below.
3. **Prove:** the test, versions, device and date are recorded. Competitors are tested again before each Stable release.

## What each one does well, and where Mail must be better

| Competitor | Strengths to match | Weak point found | Mail must show |
| --- | --- | --- | --- |
| **Gmail** | Search, labels, spam filtering, [subscription list](https://blog.google/products/gmail/new-manage-subscriptions-unsubscribe/), a [copy button for codes](https://9to5google.com/2026/09/19/gmail-copy-code/) | The copy button is on phones, not the web. [AI Inbox](https://www.androidauthority.com/gmail-ai-inbox-update-google-i-o-3668398/) came to paying subscribers | Codes copied from the list on web, Linux and Android. Every feature for everyone |
| **Proton Mail** | [Tracker blocking, aliases, link checks](https://proton.me/mail), [passwords and end dates on messages](https://proton.me/mail-private) | Snooze and send later at any time are listed under [paid plans](https://proton.me/mail/pricing) | The same tools without a plan, plus a list of what was blocked in each message |
| **Thunderbird** | Many accounts, tags, filters, add-ons, encryption, open standards | A true conversation view is still on its [desktop roadmap](https://roadmaps.thunderbird.net/en-US/desktop). People report [stalled push on Android](https://support.mozilla.org/en-US/questions/1494185) | Conversations from the first release. The seven-day notification test |
| **Mailspring** | [One inbox, snooze, send later, templates, fast Linux app](https://github.com/Foundry376/Mailspring) | Desktop only. [Unlimited use needs Pro](https://www.sourceforge.net/software/product/DarwinMail) | No limits. The same features on phone and web |
| **Spark** | [Priority senders, new-sender screening, shared inboxes, comments](https://apps.apple.com/us/app/spark-ai-email-calendar/id997102246) | Runs on [the company's cloud](https://apps.apple.com/gb/app/id997102246). Reviewers object to the [price and to lost smart folders](https://apps.apple.com/br/app/spark-mail-e-mail-com-ai/id6445813049?l=en-GB) | Shared inboxes on my own server. A feature people use is not removed in an update |
| **HEY** | [Sender screening, reply later, receipts apart from mail](https://hey.com/features/) | Sorts by sender, so one shop's [receipts and newsletters land together](https://medium.com/@jonathan.goyvaerts/hey-com-a-review-and-why-i-wont-be-switching-8de2ee6b311e) | At least 95% of a mixed test set sorted correctly when one address sends both |
| **Superhuman** | [Speed, shortcuts, split inbox](https://clean.email/blog/email-clients/superhuman-review) | $30 a month, and splits are set up by hand | Meets the speed targets below at no cost |
| **Fastmail** | [Rules on existing mail, masked addresses](https://www.fastmail.com/blog/email-organization-filters/), offline apps, JMAP | A hosted paid service | Filter preview and undo, on any provider |
| **FairEmail** | [Safe view, unlimited accounts, no tracking](https://github.com/M66B/FairEmail) | Its F-Droid build [cannot use Google sign-in](https://f-droid.org/packages/eu.faircode.email/) | Every build signs in with my own Google project |
| **Roundcube** | Mature self-hosted webmail | Repeated 2026 flaws in message cleaning, such as [CVE-2026-25916](https://nvd.nist.gov/vuln/detail/CVE-2026-25916) | A hostile message cannot run code or load a picture, even with the cleaner switched off in the test |
| **Bulwark, Hmelj** | Modern self-hosted webmail | [Bulwark](https://github.com/bulwarkmail/webmail) needs Stalwart. [Hmelj](https://github.com/thehijacker/hmelj) is a web client. Its code is not audited yet | Ordinary IMAP accounts, and real Android and Linux apps |

Outlook, Apple Mail, eM Client, Evolution and Canary are not studied yet. That is part of phase 0.

## Measured targets

| Area | Target |
| --- | --- |
| Codes | At least 98% of offered codes correct and 95% of real codes found, on 600 or more synthetic messages in 10 or more languages. No code offered in any failed-sender test |
| Copying a code | One action, from list, notification or widget |
| New mail | 95% of test messages notify within 30 seconds of reaching the provider, over seven days |
| Opening a message | Under 100 ms for stored mail on a mid-range phone, 95% of the time |
| Search | First results under 300 ms with 100,000 messages |
| Large mailboxes | 200,000 messages scroll without dropped input |
| Sending | No lost or doubled message in 1,000 interrupted sends |
| Access | Every task can be done by keyboard and by screen reader |
| Battery | No worse than Gmail over the same day on the same phone |

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T00:51:58+00:00 |
