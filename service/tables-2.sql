-- Folders and messages. SPDX-License-Identifier: Apache-2.0
-- Names, labels, messages, what was read from them and codes are locked with the key of their person. Not locked are numbers,
-- sizes, times, and whether a message was read, answered or marked.
alter table accounts add unique (id, person);
alter table accounts add column trouble text, add column tries integer not null default 0, add column fetched timestamptz,
    add column next_at timestamptz not null default now(), add column holder text, add column held_until timestamptz;
create table folders (
    id bigint generated always as identity primary key,
    person bigint not null,
    account bigint not null,
    name bytea,
    role text not null check (role in ('', 'inbox', 'sent', 'drafts', 'trash', 'junk', 'archive', 'all', 'flagged')),
    validity bigint not null,
    state bigint not null default 0,
    next_uid bigint not null default 0,
    held bigint not null default 0,
    unique (id, person),
    foreign key (account, person) references accounts (id, person) on delete cascade
);
create index folders_account on folders (account);
-- One message is here once, however many folders it is in. `mark` is made from what it says and the key of its person.
create table messages (
    id bigint generated always as identity primary key,
    person bigint not null,
    account bigint not null,
    mark text not null,
    at timestamptz not null,
    size bigint not null,
    whole boolean not null,
    raw bytea not null,
    card bytea,
    trouble text,
    code bytea,
    code_until timestamptz,
    gone timestamptz,
    unique (id, person),
    unique (account, mark),
    foreign key (account, person) references accounts (id, person) on delete cascade
);
alter table messages alter column raw set storage external, alter column card set storage external;
create index messages_gone on messages (account) where gone is not null;
create index messages_unread on messages (account) where card is null;
create index messages_code on messages (code_until) where code is not null;
-- Where a message is, and with which number at the server.
create table places (
    person bigint not null,
    folder bigint not null,
    uid bigint not null,
    message bigint not null,
    flags integer not null,
    words bytea,
    primary key (folder, uid),
    foreign key (folder, person) references folders (id, person) on delete cascade,
    foreign key (message, person) references messages (id, person) on delete cascade
);
create index places_message on places (message);
alter table folders enable row level security;
alter table messages enable row level security;
alter table places enable row level security;
create policy own on folders using (person = this_person());
create policy own on messages using (person = this_person());
create policy own on places using (person = this_person());
-- The part that fetches mail works for everybody, so it asks here whose turn it is. It learns two numbers and nothing else.
create function claim_account(who text, seconds bigint) returns table (id bigint, person bigint) language sql security definer set search_path = public, pg_temp as
    $$ update accounts a set holder = who, held_until = now() + make_interval(secs => least(greatest(seconds, 1), 3600)) where a.id = (
        select c.id from accounts c join people p on p.id = c.person where not p.blocked and c.secret is not null and c.next_at <= now() and (c.held_until is null or c.held_until < now())
        order by c.next_at limit 1 for update of c skip locked) returning a.id, a.person $$;
create function free_accounts() returns void language sql security definer set search_path = public, pg_temp as
    $$ update accounts set holder = null, held_until = null where holder is not null $$;
create function forget_codes() returns void language sql security definer set search_path = public, pg_temp as
    $$ update messages set code = null, code_until = null where code is not null and code_until < now() $$;
revoke all on function claim_account(text, bigint), free_accounts(), forget_codes() from public;
grant execute on function claim_account(text, bigint), free_accounts(), forget_codes() to mail_app;
grant update (trouble, tries, fetched, next_at, holder, held_until) on accounts to mail_app;
grant select, insert (person, account, role, validity), update (name, role, validity, state, next_uid, held), delete on folders to mail_app;
grant select, insert (person, account, mark, at, size, whole, raw, card, trouble, code, code_until), update (card, trouble, code, code_until, gone), delete on messages to mail_app;
grant select, insert, update (message, flags, words), delete on places to mail_app;
