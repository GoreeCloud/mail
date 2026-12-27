-- Conversations, search, and news for the apps. SPDX-License-Identifier: Apache-2.0
-- `version` goes up with every change of an account. Each thing remembers when it came and when it last changed, so an app can ask
-- what is new since it last looked. The database counts by itself, so no part of the program can forget it.
alter table accounts add column version bigint not null default 0, add column floor bigint not null default 0;
alter table folders add column made bigint not null default 0, add column changed bigint not null default 0, add column delimiter text not null default '';
alter table messages add column made bigint not null default 0, add column changed bigint not null default 0, add column turn integer not null default 0,
    add column thread bigint, add column search bytea;
alter table messages alter column search set storage external;
create index messages_list on messages (account, at desc, id desc) where gone is null;
create index messages_every on messages (person, at desc, id desc) where gone is null;
create index places_both on places (message, folder);
drop index places_message;
create index messages_thread on messages (account, thread);
create sequence threads;
-- Which conversation a message number belongs to. Only a mark of the number is kept, made with the key of the person.
create table links (
    person bigint not null,
    account bigint not null,
    mark text not null,
    thread bigint not null,
    primary key (account, mark),
    foreign key (account, person) references accounts (id, person) on delete cascade
);
-- What is no longer there, so that an app can hear about it.
create table removed (
    person bigint not null,
    account bigint not null,
    kind text not null check (kind in ('message', 'folder')),
    item bigint not null,
    turn integer not null default 0,
    thread bigint,
    version bigint not null,
    at timestamptz not null default now(),
    foreign key (account, person) references accounts (id, person) on delete cascade
);
create index removed_account on removed (account, version);
alter table links enable row level security;
alter table removed enable row level security;
create policy own on links using (person = this_person());
create policy own on removed using (person = this_person());
-- The number of this change. All that happens together gets the same one. Nothing if the account itself is being removed.
create function this_version(which bigint) returns bigint language plpgsql set search_path = public, pg_temp as $$
declare had text := current_setting('mail.version_' || which, true); v bigint;
begin
    if had is not null and had <> '' then return had::bigint; end if;
    update accounts set version = version + 1 where id = which returning version into v;
    if v is not null then perform set_config('mail.version_' || which, v::text, true); end if;
    return v;
end $$;
create function message_changes() returns trigger language plpgsql set search_path = public, pg_temp as $$
declare v bigint := this_version(new.account);
begin
    if v is null then return new; end if;
    new.changed := v;
    if tg_op = 'INSERT' then
        new.made := v;
    elsif old.gone is null and (new.gone is not null or new.thread is distinct from old.thread) then
        insert into removed (person, account, kind, item, turn, thread, version) values (old.person, old.account, 'message', old.id, old.turn, old.thread, v);
    end if;
    -- A name that an app has seen end is never used again.
    if tg_op = 'UPDATE' and new.gone is null and (old.gone is not null or new.thread is distinct from old.thread) then
        new.turn := old.turn + 1;
        new.made := v;
    end if;
    return new;
end $$;
create trigger count_new before insert on messages for each row execute function message_changes();
create trigger count_change before update on messages for each row
    when (old.gone is distinct from new.gone or old.card is distinct from new.card or old.thread is distinct from new.thread) execute function message_changes();
create function place_changes() returns trigger language plpgsql set search_path = public, pg_temp as $$
declare f bigint := case when tg_op = 'DELETE' then old.folder else new.folder end; v bigint;
begin
    select this_version(account) into v from folders where id = f;
    if v is null then
        -- The folder itself is being removed, but its messages may stay in others.
        select this_version(account) into v from messages where id = old.message;
        if v is null then return null; end if;
    end if;
    update folders set changed = v where id = f and changed <> v;
    if tg_op <> 'INSERT' then update messages set changed = v where id = old.message and changed <> v; end if;
    if tg_op <> 'DELETE' then update messages set changed = v where id = new.message and changed <> v; end if;
    return null;
end $$;
create trigger count after insert or update or delete on places for each row execute function place_changes();
create function folder_changes() returns trigger language plpgsql set search_path = public, pg_temp as $$
declare v bigint := this_version(case when tg_op = 'DELETE' then old.account else new.account end);
begin
    if tg_op = 'DELETE' then
        if v is not null then insert into removed (person, account, kind, item, version) values (old.person, old.account, 'folder', old.id, v); end if;
        return null;
    end if;
    if v is not null then
        new.changed := v;
        if tg_op = 'INSERT' then new.made := v; end if;
    end if;
    return new;
end $$;
create trigger count_new before insert on folders for each row execute function folder_changes();
create trigger count_change before update on folders for each row
    when (old.name is distinct from new.name or old.role is distinct from new.role or old.delimiter is distinct from new.delimiter) execute function folder_changes();
create trigger count_end after delete on folders for each row execute function folder_changes();
grant usage on sequence threads to mail_app;
grant update (version, floor) on accounts to mail_app;
grant update (delimiter, changed) on folders to mail_app;
grant insert (thread, search), update (thread, search, changed) on messages to mail_app;
grant select, insert on links to mail_app;
grant select, insert, delete on removed to mail_app;
