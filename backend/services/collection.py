import json
import re
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, uuid4, uuid5

import httpx

from backend.config.settings import get_settings
from backend.models.observations import CompetitorInput, ImportBatch, ProductInput


def now():
    return datetime.now(timezone.utc).isoformat()


def stable_id(*parts):
    return str(uuid5(NAMESPACE_URL, json.dumps(parts, ensure_ascii=False)))


def normalize(value):
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def product_id(product):
    return stable_id("product", normalize(product.brand), normalize(product.model), product.ram_gb, product.storage_gb)


def competitor_id(name):
    return stable_id("competitor", normalize(name))


def add_competitor(db, competitor: CompetitorInput):
    key = competitor_id(competitor.name)
    db.execute("insert into competitors(id,name,website) values(?,?,?) on conflict do nothing",
               (key, competitor.name.strip(), str(competitor.website)))
    return db.one("select * from competitors where id=?", (key,))


def add_product(db, product: ProductInput):
    key = product_id(product)
    db.execute("insert into products(id,brand,model,ram_gb,storage_gb,category) values(?,?,?,?,?,?) on conflict do nothing",
               (key, product.brand.strip(), product.model.strip(), product.ram_gb, product.storage_gb, product.category))
    return db.one("select * from products where id=?", (key,))


def listing(db, item):
    cid, pid = competitor_id(item.competitor), product_id(item.product)
    if not db.one("select id from competitors where id=? and active=1", (cid,)):
        raise ValueError(f"Competitor {item.competitor} is not tracked")
    if not db.one("select id from products where id=? and active=1", (pid,)):
        raise ValueError(f"Unmatched product variant: {item.product.brand} {item.product.model} {item.product.ram_gb}/{item.product.storage_gb} GB")
    key = stable_id("listing", cid, pid, item.external_id)
    db.execute("insert into product_listings values(?,?,?,?) on conflict do nothing", (key, cid, pid, item.external_id))
    return key


THEMES = {
    "Delivery": ("Marketplace", r"\b(delivery|delayed|late|shipping|courier)\b"),
    "Returns & support": ("Marketplace", r"\b(return|refund|support|replacement|service)\b"),
    "Packaging": ("Marketplace", r"\b(packaging|package|box|sealed)\b"),
    "Battery": ("Product", r"\b(battery|charging|charge)\b"),
    "Camera": ("Product", r"\b(camera|photos|photography)\b"),
    "Performance": ("Product", r"\b(performance|lag|heating|smooth|speed)\b"),
    "Display": ("Product", r"\b(display|screen)\b"),
    "Value": ("Product", r"\b(value|price|affordable)\b"),
}


def analyze_review(rating, body):
    sentiment = "Positive" if rating >= 4 else "Negative" if rating <= 2 else "Neutral"
    themes = [{"name": name, "scope": scope} for name, (scope, pattern) in THEMES.items() if re.search(pattern, body, re.I)]
    return sentiment, themes



def ingest(db, batch: ImportBatch, sample: bool, method: str):
    started = now()
    count = 0
    memory_items = []

    if not sample and any(
        item.source_url.host.endswith('.invalid')
        or item.external_id.startswith('demo-')
        for item in [*batch.observations, *batch.reviews]
    ):
        raise ValueError(
            "Synthetic fixture identifiers are only allowed in demo mode"
        )

    # Process price observations
    for item in batch.observations:
        lid = listing(db, item)
        timestamp = item.observed_at.isoformat()
        key = stable_id("price", lid, timestamp, sample)

        if db.one("select id from price_history where id=?", (key,)):
            continue

        source = stable_id(
            "source", str(item.source_url), timestamp, method, sample
        )

        db.execute(
            "insert into data_sources values(?,?,?,?,?) on conflict do nothing",
            (source, str(item.source_url), timestamp, method, int(sample))
        )

        inserted = db.execute(
            "insert into price_history values(?,?,?,?,?,?,?,?,?) on conflict do nothing",
            (
                key, lid, source, timestamp,
                int(item.price * 100),
                int(item.mrp * 100) if item.mrp is not None else None,
                item.conditional_offer,
                item.availability,
                int(sample)
            )
        )

        count += inserted.rowcount

        if inserted.rowcount:
            memory_items.append({
                "type": "price",
                "competitor": item.competitor,
                "brand": item.product.brand,
                "model": item.product.model,
                "ram_gb": item.product.ram_gb,
                "storage_gb": item.product.storage_gb,
                "price": float(item.price),
                "mrp": float(item.mrp) if item.mrp is not None else None,
                "availability": item.availability,
                "offer": item.conditional_offer,
                "observed_at": timestamp,
                "source_url": str(item.source_url),
                "sample_data": sample,
            })

    # Process customer reviews
    for item in batch.reviews:
        lid = listing(db, item)
        key = stable_id("review", lid, item.review_id, sample)

        if db.one("select id from reviews where id=?", (key,)):
            continue

        timestamp = item.observed_at.isoformat()

        source = stable_id(
            "source", str(item.source_url), timestamp, method, sample
        )

        db.execute(
            "insert into data_sources values(?,?,?,?,?) on conflict do nothing",
            (source, str(item.source_url), timestamp, method, int(sample))
        )

        inserted = db.execute(
            "insert into reviews values(?,?,?,?,?,?,?) on conflict do nothing",
            (key, lid, source, timestamp, item.rating, item.body, int(sample))
        )

        sentiment, themes = analyze_review(item.rating, item.body)

        db.execute(
            "insert into review_analysis values(?,?,?,?) on conflict do nothing",
            (key, sentiment, json.dumps(themes), "rating + keyword rules")
        )

        count += inserted.rowcount

        if inserted.rowcount:
            memory_items.append({
                "type": "review",
                "competitor": item.competitor,
                "brand": item.product.brand,
                "model": item.product.model,
                "rating": item.rating,
                "review": item.body,
                "observed_at": timestamp,
                "source_url": str(item.source_url),
                "sample_data": sample,
            })

    # Record scan history
    scan_result = {
        "id": str(uuid4()),
        "started_at": started,
        "completed_at": now(),
        "method": method,
        "status": "completed",
        "inserted_count": count,
        "sample_data": int(sample),
    }

    db.execute(
        "insert into scan_history values(?,?,?,?,?,?,?)",
        tuple(scan_result.values())
    )

    scan_result["memory_items"] = memory_items

    return scan_result


CATALOG = [
    ("Apple", "iPhone 15", 6, 128, 59999), ("Samsung", "Galaxy S24", 8, 256, 52999),
    ("OnePlus", "12R", 8, 128, 32999), ("Google", "Pixel 8a", 8, 128, 34999),
    ("Motorola", "Edge 50 Pro", 8, 256, 27999),
]
COMPETITORS = [("Amazon India", "https://www.amazon.in"), ("Flipkart", "https://www.flipkart.com")]
BASE_TIME = datetime(2026, 12, 1, 10, tzinfo=timezone.utc)


def seed_catalog(db):
    for name, url in COMPETITORS:
        add_competitor(db, CompetitorInput(name=name, website=url))
    for brand, model, ram, storage, _ in CATALOG:
        add_product(db, ProductInput(brand=brand, model=model, ram_gb=ram, storage_gb=storage))


def sample_batch(day_start=0, day_end=7, with_reviews=False):
    observations, reviews = [], []
    for index, (brand, model, ram, storage, price) in enumerate(CATALOG):
        product = dict(brand=brand, model=model, ram_gb=ram, storage_gb=storage)
        for market, (competitor, _) in enumerate(COMPETITORS):
            external = f"demo-{market}-{index}"
            url = f"https://example.invalid/marketintel/{external}"
            base = dict(competitor=competitor, product=product, external_id=external, source_url=url)
            for day in range(day_start, day_end):
                shift = (day // 2) * (450 + index * 100) + (day % 3) * 100
                discount = 1800 if market == 1 and index == 0 and day >= 5 else 0
                if market == 1 and index == 0 and day >= 7:
                    discount += 4000
                observations.append(dict(**base, observed_at=BASE_TIME + timedelta(days=day),
                    price=price + (800 if market == 1 else 0) - shift - discount,
                    mrp=price + 7000, conditional_offer="Illustrative ₹1,000 bank offer" if day >= 5 and market == 1 else "",
                    availability="out_of_stock" if index == 3 and market == 0 and 6 <= day < 8 else "in_stock"))
            if with_reviews:
                examples = [(5, "Camera and display are excellent."), (4, "Smooth performance and good battery.")]
                if market == 1:
                    examples += [(1, "Delivery was delayed by three days."), (2, "Late shipping and poor delivery communication."), (2, "The courier delivery was late.")]
                else:
                    examples += [(2, "Battery drains too fast."), (3, "Packaging was acceptable."), (5, "Good value and camera.")]
                for n, (rating, body) in enumerate(examples):
                    reviews.append(dict(**base, observed_at=BASE_TIME + timedelta(days=6), review_id=f"sample-{n}", rating=rating, body=body))
    return ImportBatch(observations=observations, reviews=reviews)


def seed_demo(db):
    if db.one("select id from scan_history where method='demo seed' and sample_data=1"):
        return
    seed_catalog(db)
    ingest(db, sample_batch(with_reviews=True), True, "demo seed")


def scan(db, mode):
    if mode == "demo":
        latest = db.one("select max(observed_at) as last from price_history where sample_data=1")
        day = (datetime.fromisoformat(latest["last"]) - BASE_TIME).days + 1 if latest and latest["last"] else 0
        if day > 30:
            raise ValueError("The 31-day simulated scenario is complete")
        batch = sample_batch(day, day + 1)
        active_products = {row["id"] for row in db.rows("select id from products where active=1")}
        active_competitors = {row["id"] for row in db.rows("select id from competitors where active=1")}
        batch.observations = [item for item in batch.observations if product_id(item.product) in active_products and competitor_id(item.competitor) in active_competitors]
        if not batch.observations:
            raise ValueError("No active demo listings to scan")
        return ingest(db, batch, True, "demo scan")
    settings = get_settings()
    if not settings.permitted_feed_url:
        raise ValueError("Configure PERMITTED_FEED_URL for live scans or import reviewed observations")
    headers = {"Authorization": f"Bearer {settings.permitted_feed_token}"} if settings.permitted_feed_token else {}
    response = httpx.get(settings.permitted_feed_url, headers=headers, timeout=15, follow_redirects=False)
    response.raise_for_status()
    return ingest(db, ImportBatch.model_validate(response.json()), False, "authorized feed")


def search_sources(query):
    key = get_settings().brave_api_key
    if not key:
        raise ValueError("Configure BRAVE_API_KEY to enable source discovery")
    response = httpx.get("https://api.search.brave.com/res/v1/web/search", params={"q": query, "count": 8, "country": "IN"},
                         headers={"X-Subscription-Token": key, "Accept": "application/json"}, timeout=15)
    response.raise_for_status()
    return [{"title": result["title"], "url": result["url"], "snippet": result.get("description", ""), "retrieved_at": now()}
            for result in response.json().get("web", {}).get("results", [])]
