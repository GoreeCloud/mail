-- The first tables of Mail. SPDX-License-Identifier: Apache-2.0
revoke create on schema public from public;
create table people (
    id bigint generated always as identity primary key,
    identity text not null unique check (identity <> ''),
    name text not null,
    email text,
    key bytea not null,
    blocked boolean not null default false,
    made timestamptz not null default now(),
    seen timestamptz not null default now()
);
create table sessions (
    id text primary key,
    person bigint not null references people on delete cascade,
    since bigint not null,
    seen bigint not null
);
create index sessions_person on sessions (person);
create table accounts (
    id bigint generated always as identity primary key,
    person bigint not null references people on delete cascade,
    name text not null,
    address text not null,
    host text not null,
    port integer not null check (port between 1 and 65535),
    login text not null,
    secret bytea,
    made timestamptz not null default now(),
    unique (person, address)
);
create function this_person() returns bigint language sql stable as $$ select nullif(current_setting('mail.person', true), '')::bigint $$;
create function this_text(name text) returns text language sql stable as $$ select nullif(current_setting(name, true), '') $$;
alter table people enable row level security;
alter table sessions enable row level security;
alter table accounts enable row level security;
create policy own on people using (id = this_person() or identity = this_text('mail.identity'));
create policy own on sessions using (person = this_person() or id = this_text('mail.session')) with check (person = this_person());
create policy own on accounts using (person = this_person());
create function tidy_sessions(seen_until bigint, since_until bigint) returns void language sql security definer set search_path = public, pg_temp as
    $$ delete from sessions where seen <= least(seen_until, (extract(epoch from now()) * 1000000000)::bigint) and seen <= seen_until or since <= least(since_until, (extract(epoch from now()) * 1000000000)::bigint) $$;
revoke all on function tidy_sessions(bigint, bigint) from public;
grant execute on function tidy_sessions(bigint, bigint) to mail_app;
grant usage on schema public to mail_app;
grant select, insert (identity, name, email, key), update (name, email, seen) on people to mail_app;
grant select, insert, delete, update (seen) on sessions to mail_app;
grant select, insert (person, name, address, host, port, login), update (secret), delete on accounts to mail_app;
