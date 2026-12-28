-- Run once in Supabase: SQL Editor -> New query -> paste -> Run
create table if not exists public.my_work_hours (
  work_date      date primary key default current_date,
  hours_rvh      numeric(4,2) not null default 0 check (hours_rvh between 0 and 24),
  hours_tandoori numeric(4,2) not null default 0 check (hours_tandoori between 0 and 24),
  day            varchar(15) generated always as (
                   case extract(isodow from work_date)
                     when 1 then 'Monday'    when 2 then 'Tuesday'
                     when 3 then 'Wednesday' when 4 then 'Thursday'
                     when 5 then 'Friday'    when 6 then 'Saturday'
                     else 'Sunday' end
                 ) stored,
  total_hours    numeric(5,2) generated always as (hours_rvh + hours_tandoori) stored,
  check (hours_rvh + hours_tandoori <= 24)
);

-- The app connects server-side as the database owner. RLS on with no policies
-- keeps the table closed to the public API.
alter table public.my_work_hours enable row level security;
revoke all on public.my_work_hours from anon, authenticated;
