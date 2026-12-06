begin;

create table if not exists public.rbr_race_times (
    track text not null,
    laps smallint not null check (laps between 1 and 3),
    driver_key text not null,
    driver text not null check (char_length(driver) between 1 and 12),
    time_ms integer not null check (time_ms between 8000 and 3600000),
    updated_at timestamptz not null default now(),
    primary key (track, laps, driver_key)
);

alter table public.rbr_race_times enable row level security;
revoke all on public.rbr_race_times from public, anon, authenticated;

create index if not exists rbr_race_times_best_idx
    on public.rbr_race_times (track, laps, time_ms, driver_key);

create or replace function public.rbr_submit_time(
    p_track text, p_name text, p_laps integer, p_ms integer
) returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
    clean_name text := btrim(normalize(p_name, NFKC));
begin
    if p_track is distinct from 'unicamp-v11'
        or p_laps is null or p_laps not between 1 and 3
        or p_ms is null or p_ms not between 8000 * p_laps and 3600000
        or clean_name is null or char_length(clean_name) not between 1 and 12
        or clean_name ~ '[[:cntrl:]]'
    then
        return false;
    end if;

    insert into public.rbr_race_times as existing
        (track, laps, driver_key, driver, time_ms)
    values (p_track, p_laps, lower(clean_name), clean_name, p_ms)
    on conflict (track, laps, driver_key) do update
        set driver = excluded.driver, time_ms = excluded.time_ms, updated_at = now()
        where excluded.time_ms < existing.time_ms;

    return true;
end;
$$;

create or replace function public.rbr_top_times(p_track text, p_laps integer)
returns table (driver text, time_ms integer)
language sql
stable
security definer
set search_path = ''
as $$
    select r.driver, r.time_ms
    from public.rbr_race_times as r
    where p_track = 'unicamp-v11' and r.track = p_track and r.laps = p_laps
    order by r.time_ms, r.driver_key
    limit 50;
$$;

revoke all on function public.rbr_submit_time(text, text, integer, integer) from public;
revoke all on function public.rbr_top_times(text, integer) from public;
grant execute on function public.rbr_submit_time(text, text, integer, integer) to anon, authenticated;
grant execute on function public.rbr_top_times(text, integer) to anon, authenticated;

commit;
