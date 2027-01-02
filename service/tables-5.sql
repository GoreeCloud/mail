-- Pictures of senders. SPDX-License-Identifier: Apache-2.0
-- A picture is fetched once for everybody here, for a whole website. Its name and the picture are locked with the main key, so the
-- database shows only how many there are. Who gets mail from where is in `senders`, as a mark that only the person's own key gives.
create table pictures (
    id bigint generated always as identity primary key,
    mark text not null unique,
    website bytea not null,
    data bytea,
    tries integer not null default 0,
    next_at timestamptz not null default now(),
    held_until timestamptz,
    wanted timestamptz not null default now()
);
alter table pictures alter column data set storage external;
create index pictures_next on pictures (next_at);
create table senders (
    person bigint not null,
    account bigint not null,
    mark text not null,
    picture bigint not null references pictures on delete cascade,
    primary key (account, mark),
    foreign key (account, person) references accounts (id, person) on delete cascade
);
create index senders_picture on senders (picture);
create index senders_person on senders (person, mark);
alter table pictures enable row level security;
alter table senders enable row level security;
create policy own on senders using (person = this_person());
-- Whoever has no mail from there does not even learn that there is a picture.
create policy own on pictures for select using (exists (select from senders s where s.picture = pictures.id and s.person = this_person()));
create function want_picture(which text, name bytea) returns bigint language sql security definer set search_path = public, pg_temp as
    $$ insert into pictures (mark, website) values (which, name) on conflict (mark) do update set wanted = now() returning id $$;
-- The part that fetches pictures works for everybody, so it asks here which one is next. New ones come first.
create function claim_picture(seconds bigint) returns table (id bigint, mark text, website bytea) language sql security definer set search_path = public, pg_temp as
    $$ update pictures p set held_until = now() + make_interval(secs => least(greatest(seconds, 1), 3600)) where p.id = (
        select c.id from pictures c where c.next_at <= now() and (c.held_until is null or c.held_until < now()) order by c.data is not null, c.next_at limit 1 for update of c skip locked) returning p.id, p.mark, p.website $$;
-- `found` comes with a picture, `none` says that the website has none, and after `away` the old one stays.
create function keep_picture(which bigint, what text, new bytea) returns void language plpgsql security definer set search_path = public, pg_temp as $$
declare had boolean;
begin
    select data is not null into had from pictures where id = which for update;
    update pictures set held_until = null, tries = case what when 'away' then least(tries + 1, 20) else 0 end,
        data = case what when 'found' then new when 'none' then null else data end,
        next_at = now() + case what when 'found' then interval '30 days' when 'none' then interval '7 days' else least(interval '1 hour' * power(2, least(tries, 10)), interval '7 days') end where id = which;
    -- The apps hear that there is something new to show.
    if what = 'found' and not had then update accounts set version = version + 1 where id in (select account from senders where picture = which); end if;
end $$;
create function forget_pictures() returns void language sql security definer set search_path = public, pg_temp as
    $$ delete from pictures p where p.wanted < now() - interval '1 hour' and not exists (select from senders s where s.picture = p.id) $$;
revoke all on function want_picture(text, bytea), claim_picture(bigint), keep_picture(bigint, text, bytea), forget_pictures() from public;
grant execute on function want_picture(text, bytea), claim_picture(bigint), keep_picture(bigint, text, bytea), forget_pictures() to mail_app;
grant select on pictures to mail_app;
grant select, insert on senders to mail_app;
