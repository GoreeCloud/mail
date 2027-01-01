-- The first steps of a person, and what somebody chooses for a new account. SPDX-License-Identifier: Apache-2.0
-- `guide` is how far somebody is: 0 new, 1 past the first account, 2 past the setup, 3 past the tips too.
alter table people add column guide smallint not null default 0 check (guide between 0 and 3);
-- `since` leaves out what is older. `total` is how many messages the first look found, so that an app can show how far it is.
alter table accounts add column color smallint not null default 0 check (color between 0 and 4), add column since timestamptz, add column total bigint;
grant update (guide) on people to mail_app;
grant insert (color, since), update (total) on accounts to mail_app;
