-- Portable relational schema used by PostgreSQL and the local SQLite demo.
create table if not exists competitors (
    id text primary key, name text not null unique, website text not null,
    active integer not null default 1 check (active in (0,1))
);
create table if not exists products (
    id text primary key, brand text not null, model text not null,
    ram_gb integer not null check (ram_gb > 0), storage_gb integer not null check (storage_gb > 0),
    category text not null default 'Smartphones', active integer not null default 1 check (active in (0,1)),
    unique (brand, model, ram_gb, storage_gb)
);
create table if not exists product_listings (
    id text primary key, competitor_id text not null references competitors(id),
    product_id text not null references products(id), external_id text not null,
    unique (competitor_id, product_id, external_id)
);
create table if not exists data_sources (
    id text primary key, url text not null, observed_at text not null,
    method text not null, sample_data integer not null check (sample_data in (0,1))
);
create table if not exists scan_history (
    id text primary key, started_at text not null, completed_at text not null,
    method text not null, status text not null, inserted_count integer not null,
    sample_data integer not null check (sample_data in (0,1))
);
create table if not exists price_history (
    id text primary key, listing_id text not null references product_listings(id),
    source_id text not null references data_sources(id), observed_at text not null,
    price_paise integer not null check (price_paise > 0), mrp_paise integer check (mrp_paise >= price_paise),
    conditional_offer text not null default '', availability text not null check (availability in ('in_stock','out_of_stock','unknown')),
    sample_data integer not null check (sample_data in (0,1)),
    unique (listing_id, observed_at, sample_data)
);
create table if not exists reviews (
    id text primary key, listing_id text not null references product_listings(id),
    source_id text not null references data_sources(id), observed_at text not null,
    rating integer not null check (rating between 1 and 5), body text not null,
    sample_data integer not null check (sample_data in (0,1))
);
create table if not exists review_analysis (
    review_id text primary key references reviews(id), sentiment text not null,
    themes_json text not null, method text not null
);
create table if not exists strategic_recommendations (
    id text primary key, created_at text not null, category text not null,
    title text not null, fact text not null, interpretation text not null, action text not null,
    confidence text not null, evidence_json text not null, sample_data integer not null check (sample_data in (0,1))
);
create table if not exists alerts (
    id text primary key, created_at text not null, kind text not null, title text not null,
    detail text not null, severity text not null, evidence_json text not null,
    acknowledged integer not null default 0 check (acknowledged in (0,1)), sample_data integer not null check (sample_data in (0,1))
);
create table if not exists intelligence_reports (
    id text primary key, created_at text not null, title text not null,
    content text not null, sample_data integer not null check (sample_data in (0,1))
);
create index if not exists listings_product_idx on product_listings(product_id);
create index if not exists prices_lookup_idx on price_history(sample_data,listing_id,observed_at desc);
create index if not exists prices_source_idx on price_history(source_id);
create index if not exists reviews_listing_idx on reviews(sample_data,listing_id,observed_at desc);
create index if not exists reviews_source_idx on reviews(source_id);
create index if not exists alerts_mode_idx on alerts(sample_data,acknowledged,created_at desc);
create index if not exists reports_mode_idx on intelligence_reports(sample_data,created_at desc);
