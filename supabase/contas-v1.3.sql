begin;
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
create schema if not exists rbr_private;
revoke all on schema rbr_private from public, anon, authenticated;

create table if not exists rbr_private.pilots (
  name_key text primary key,
  pilot text not null,
  password_hash text not null,
  failed_attempts integer not null default 0,
  locked_until timestamptz not null default '-infinity'
);
create table if not exists rbr_private.sessions (
  token_hash bytea primary key,
  name_key text not null references rbr_private.pilots(name_key) on delete cascade,
  expires_at timestamptz not null
);
create index if not exists rbr_sessions_expiry on rbr_private.sessions(expires_at);
create table if not exists rbr_private.finishes (
  name_key text not null references rbr_private.pilots(name_key) on delete cascade,
  race_id text not null,
  mode text not null check (mode in ('solo','online')),
  position integer not null check (position between 1 and 6),
  finished_at timestamptz not null default now(),
  primary key(name_key,race_id)
);
revoke all on all tables in schema rbr_private from public, anon, authenticated;

create or replace function public.rbr_v13_login(p_name text,p_password text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  clean text := btrim(normalize(p_name, NFKC));
  account_key text := lower(clean);
  account_row rbr_private.pilots%rowtype;
  raw_token text;
begin
  if clean is null or char_length(clean) not between 2 and 12 or clean ~ '[[:cntrl:]]'
    or p_password is null or octet_length(p_password) not between 4 and 64 then
    return jsonb_build_object('ok',false,'reason','validation');
  end if;
  select * into account_row from rbr_private.pilots where name_key=account_key for update;
  if not found then
    insert into rbr_private.pilots(name_key,pilot,password_hash)
    values (account_key,clean,extensions.crypt(p_password,extensions.gen_salt('bf',10)))
    on conflict do nothing;
    select * into account_row from rbr_private.pilots where name_key=account_key for update;
  end if;
  if account_row.locked_until > now() then
    return jsonb_build_object('ok',false,'reason','locked');
  end if;
  if extensions.crypt(p_password,account_row.password_hash) <> account_row.password_hash then
    update rbr_private.pilots
      set failed_attempts=case when failed_attempts>=4 then 0 else failed_attempts+1 end,
          locked_until=case when failed_attempts>=4 then now()+interval '5 minutes' else locked_until end
      where name_key=account_key;
    return jsonb_build_object('ok',false,'reason','password');
  end if;
  update rbr_private.pilots set failed_attempts=0,locked_until='-infinity' where name_key=account_key;
  delete from rbr_private.sessions where expires_at<now();
  raw_token=encode(extensions.gen_random_bytes(32),'hex');
  insert into rbr_private.sessions values (extensions.digest(raw_token,'sha256'),account_key,now()+interval '30 days');
  return jsonb_build_object('ok',true,'pilot',account_row.pilot,'token',raw_token);
end;
$$;

create or replace function public.rbr_v13_finish(p_token text,p_race text,p_mode text,p_position integer)
returns boolean language plpgsql security definer set search_path = '' as $$
declare
  account_key text;
begin
  if p_token is null or p_token !~ '^[a-f0-9]{64}$'
     or p_race is null or p_race !~ '^[a-zA-Z0-9_-]{5,48}$'
     or p_mode is null or p_mode not in ('solo','online')
     or p_position is null or p_position not between 1 and 6 then return false; end if;
  select name_key into account_key from rbr_private.sessions
    where token_hash=extensions.digest(p_token,'sha256') and expires_at>now();
  if not found then return false; end if;
  insert into rbr_private.finishes(name_key,race_id,mode,position)
  values(account_key,p_race,p_mode,p_position) on conflict do nothing;
  return true;
end;
$$;

create or replace function public.rbr_v13_scores()
returns table(pilot text, points bigint, races bigint, training bigint, friends bigint)
language sql stable security definer set search_path = '' as $$
  select p.pilot,sum(case f.position when 1 then 5 when 2 then 3 when 3 then 1 else 0 end),
      count(f.race_id),count(*) filter (where f.mode='solo'),count(*) filter (where f.mode='online')
    from rbr_private.pilots p left join rbr_private.finishes f using(name_key)
    group by p.name_key,p.pilot
    order by 2 desc,3 desc,p.name_key
    limit 40;
$$;

revoke all on function public.rbr_v13_login(text,text) from public;
revoke all on function public.rbr_v13_finish(text,text,text,integer) from public;
revoke all on function public.rbr_v13_scores() from public;
grant execute on function public.rbr_v13_login(text,text) to anon,authenticated;
grant execute on function public.rbr_v13_finish(text,text,text,integer) to anon,authenticated;
grant execute on function public.rbr_v13_scores() to anon,authenticated;
commit;
