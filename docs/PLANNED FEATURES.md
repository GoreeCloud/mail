# Planned features

I will deliver unified inbox, account management, conversation threading, folders/labels, smart mailboxes, durable encrypted production offline cache and sync, full-text search, rich/plain/Markdown composer, drafts, templates, signatures, snooze, scheduled send, undo-send delay, follow-up, filters, attachment previews, safe imports/exports and optional AI. Security includes remote content blocking, sandboxing, account isolation, protected credentials and qualified OpenPGP/S/MIME. IMAP/SMTP first; JMAP, Gmail and Graph later; browser companions and CLI/API/MCP scoped.

The current in-memory and Unix synthetic journal contracts do not implement real mailbox workflows. Next: production database transaction/recovery and synthetic provider contract, then qualified MIME and authorization. Acceptance requires provider tests, lossless sync, guarded sends, privacy, recovery and native runtime qualification.
