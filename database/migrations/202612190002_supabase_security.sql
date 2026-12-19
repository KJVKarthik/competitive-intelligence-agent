-- Execute on Supabase after the initial schema. Access stays server-side.
do $$
declare t text;
begin
  foreach t in array array['competitors','products','product_listings','data_sources','scan_history','price_history','reviews','review_analysis','strategic_recommendations','alerts','intelligence_reports']
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on table public.%I from anon, authenticated', t);
  end loop;
end $$;
