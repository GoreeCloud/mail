-- Who has which mailbox on our own server. SPDX-License-Identifier: Apache-2.0
-- A name belongs to one person and is never given to another, because old mail would go along. The service itself can't change this:
-- only the person who runs the server gives out mailboxes, with the owner's password.
create table mailboxes (
    name text primary key check (name ~ '^[a-z][a-z0-9._-]{1,31}$'),
    person bigint not null unique references people on delete restrict,
    made timestamptz not null default now()
);
alter table mailboxes enable row level security;
create policy own on mailboxes using (person = this_person());
