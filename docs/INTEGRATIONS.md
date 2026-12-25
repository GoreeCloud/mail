# Integrations

> Planned. No integration exists yet.

## Platform systems

| System | Use in Mail | State on December 24, 2026 |
| --- | --- | --- |
| GoreeCloud UI | Tokens, components, windows, optional frosted glass | Used by other products, alpha contract |
| GoreeCloud Identity | Sign-in and separate people | Development candidate. Another OpenID Connect provider covers the gap |
| GoreeCloud Mesh | Read-only search and status first. Sending needs a separate grant | To be designed |
| Open Sync | Theme, swipes, density and shortcuts. Never mail or secrets | To be qualified |
| Wardveil | Attachment and link checks, security events | To be qualified |
| GoreeShield | Tracker and picture protection rules | To be qualified |

## Other GoreeCloud products

| Product | Use | State |
| --- | --- | --- |
| Codi | Service and shared library | No mail libraries yet |
| Notify | Notifications | No live service. Until then, web push, and Mail's own connection on Android |
| Contacts, DAV | Address suggestions, sender names, invitations | To be connected |
| Drive | Send large files as links, save attachments | Phase 3. Drive is not released. Until then, an OpenCloud server |
| Tasks, Vault, Dispatch, Relay | Mail to task, app passwords, opening links, signed webhooks | Later |
| GoreeCloud AI, OpenRouter | Rewriting a draft first. Optional, chosen by each person, never filled in beforehand | Phase 3. GoreeCloud AI is in development and not deployed |

## Outside services

Gmail and Outlook.com through their official sign-in, and any IMAP and SMTP provider. Each person running Mail uses their own server, accounts and developer credentials. Nothing points to a GoreeCloud server by default.

**For large files,** each person can connect OpenCloud, Nextcloud, Send, Google Drive, Dropbox or OneDrive. Mail asks only for the right to add its own files and links, where the service allows that.

## Interfaces

JMAP, a small administration API, UCLI commands, Sieve import and export, signed webhooks, and a stateless MCP server with separate grants for reading and sending.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T00:51:58+00:00 |
