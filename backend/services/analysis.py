import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from backend.services.collection import now, stable_id


def price_rows(db, sample):
    return db.rows("""select h.*, s.url as source_url, s.method, l.competitor_id, l.product_id,
        c.name as competitor, p.brand, p.model, p.ram_gb, p.storage_gb
        from price_history h join data_sources s on s.id=h.source_id
        join product_listings l on l.id=h.listing_id join competitors c on c.id=l.competitor_id
        join products p on p.id=l.product_id where h.sample_data=? and c.active=1 and p.active=1
        order by h.observed_at desc,h.id""", (sample,))


def review_rows(db, sample):
    rows = db.rows("""select r.*,s.url as source_url,s.method,l.competitor_id,l.product_id,c.name as competitor,
        p.brand,p.model,a.sentiment,a.themes_json from reviews r join data_sources s on s.id=r.source_id
        join product_listings l on l.id=r.listing_id join competitors c on c.id=l.competitor_id
        join products p on p.id=l.product_id join review_analysis a on a.review_id=r.id
        where r.sample_data=? and c.active=1 and p.active=1 order by r.observed_at desc,r.id""", (sample,))
    for row in rows:
        row["themes"] = json.loads(row.pop("themes_json"))
    return rows


def evidence(row):
    return {"id": row["id"], "kind": "review" if "body" in row else "price", "source_url": row["source_url"],
            "observed_at": row["observed_at"], "competitor": row["competitor"], "sample_data": bool(row["sample_data"]),
            "detail": row["body"] if "body" in row else f'{row["brand"]} {row["model"]}: ₹{row["price_paise"] / 100:,.2f}, {row["availability"]}, offer: {row["conditional_offer"] or "none"}'}


def change_events(histories):
    changes = []
    for rows in histories.values():
        if len(rows) < 2:
            continue
        current, previous = rows[:2]
        diff = current["price_paise"] - previous["price_paise"]
        percent = round(100 * diff / previous["price_paise"], 2)
        offer = current["conditional_offer"] != previous["conditional_offer"]
        availability = current["availability"] != previous["availability"]
        if diff or offer or availability:
            changes.append({"id": stable_id("change", previous["id"], current["id"]), "competitor": current["competitor"],
                "product": f'{current["brand"]} {current["model"]}', "product_id": current["product_id"],
                "previous_price": previous["price_paise"] / 100, "current_price": current["price_paise"] / 100,
                "difference": diff / 100, "percent": percent, "offer_changed": offer, "availability_changed": availability,
                "availability": current["availability"], "offer": current["conditional_offer"], "evidence": [evidence(previous), evidence(current)]})
    return sorted(changes, key=lambda row: (row["availability_changed"], abs(row["percent"])), reverse=True)


def compare_prices(latest, products):
    by_product = defaultdict(list)
    for row in latest:
        by_product[row["product_id"]].append(row)
    comparisons = []
    for product in products:
        market_rows = defaultdict(list)
        for row in by_product[product["id"]]:
            market_rows[row["competitor"]].append(row)
        selected = [min(rows, key=lambda r: (r["availability"] != "in_stock", r["price_paise"], r["id"])) for rows in market_rows.values()]
        in_stock = sorted((r for r in selected if r["availability"] == "in_stock"), key=lambda r: r["price_paise"])
        cheapest = in_stock[0] if len(in_stock) >= 2 else None
        gap = in_stock[-1]["price_paise"] - cheapest["price_paise"] if cheapest else None
        options = [{"competitor": r["competitor"], "price": r["price_paise"] / 100, "mrp": r["mrp_paise"] / 100 if r["mrp_paise"] else None,
            "discount_percent": round(100 * (r["mrp_paise"] - r["price_paise"]) / r["mrp_paise"], 2) if r["mrp_paise"] else None,
            "availability": r["availability"], "conditional_offer": r["conditional_offer"], "evidence": evidence(r)} for r in selected]
        comparisons.append({"product": product, "listings": options, "cheapest": cheapest["competitor"] if cheapest and gap else None,
            "gap": gap / 100 if gap is not None else None, "gap_percent": round(100 * gap / cheapest["price_paise"], 2) if cheapest else None})
    return comparisons


def sentiment_summary(reviews):
    distribution, by_market = Counter(), defaultdict(Counter)
    themes = defaultdict(list)
    for row in reviews:
        sentiment = row["sentiment"]
        distribution[sentiment] += 1
        by_market[row["competitor"]][sentiment] += 1
        for theme in row["themes"]:
            themes[(row["competitor"], theme["name"], theme["scope"], sentiment)].append(row)
    return {"total": len(reviews), "distribution": [{"name": n, "value": distribution[n]} for n in ("Positive", "Neutral", "Negative")],
        "by_competitor": [{"competitor": m, **{n: counts[n] for n in ("Positive", "Neutral", "Negative")}} for m, counts in by_market.items()],
        "themes": [{"competitor": m, "name": n, "scope": s, "sentiment": sentiment, "count": len(rows), "evidence": [evidence(r) for r in rows]}
                   for (m, n, s, sentiment), rows in sorted(themes.items(), key=lambda item: -len(item[1]))],
        "method": "Rating-based sentiment and keyword theme mentions; theme sentiment is a review-level proxy."}


def insight(category, title, fact, interpretation, action, confidence, sources):
    return {"id": stable_id("insight", category, title, *[s["id"] for s in sources]), "category": category, "title": title,
            "fact": fact, "interpretation": interpretation, "action": action, "confidence": confidence, "evidence": sources}


def recommendations(comparisons, changes, sentiment):
    insights = []
    # Combine a matched product's price advantage with marketplace-wide delivery complaints.
    for row in comparisons:
        winner = row["cheapest"]
        if not winner:
            continue
        winner_listing = next(x for x in row["listings"] if x["competitor"] == winner)
        delivery = next((t for t in sentiment["themes"] if t["competitor"] == winner and t["scope"] == "Marketplace" and t["name"] == "Delivery" and t["sentiment"] == "Negative" and t["count"] >= 2), None)
        if delivery:
            p = row["product"]
            name = f'{p["brand"]} {p["model"]}'
            insights.append(insight("Opportunity", f"Reliable delivery for {name}",
                f'{winner} has the lowest observed in-stock price for {name} by up to ₹{row["gap"]:,.0f}; {delivery["count"]} negative reviews across its tracked catalog mention delivery.',
                "A lower-priced competitor has a recurring service weakness in the observed review sample. Customers may value better delivery reliability.",
                "Test a reliable-delivery guarantee alongside a price within the target margin. Measure conversion and delivery satisfaction.",
                "Medium", [x["evidence"] for x in row["listings"] if x["availability"] == "in_stock"] + delivery["evidence"]))
    for event in changes:
        if event["percent"] <= -3:
            insights.append(insight("Threat", f'{event["competitor"]}: {event["product"]} price drop',
                f'{event["product"]} fell {abs(event["percent"]):.2f}% from ₹{event["previous_price"]:,.0f} to ₹{event["current_price"]:,.0f}.',
                "A material reduction may put pressure on equivalent listings.", "Review margin, conversion and the offer terms before responding with a discount.", "High for observed change", event["evidence"]))
        if event["availability_changed"] and event["availability"] == "out_of_stock":
            insights.append(insight("Opportunity", f'Stock advantage for {event["product"]}',
                f'{event["competitor"]} changed to out of stock.', "An availability gap may create demand for a stocked alternative.",
                "Validate inventory and test targeted availability messaging.", "Medium", event["evidence"]))
    for row in comparisons:
        if row["gap_percent"] is not None and row["gap_percent"] <= 3:
            product = row["product"]
            insights.append(insight("Recommendation", f'Protect margin on {product["brand"]} {product["model"]}',
                f'Observed in-stock price spread is {row["gap_percent"]:.2f}% for this matched variant.',
                "Closely matched prices may reduce the value of another price cut.", "Test service, accessories or warranty bundles and compare contribution margin.", "Medium", [x["evidence"] for x in row["listings"] if x["availability"] == "in_stock"]))
    return sorted(insights, key=lambda x: {"Opportunity": 0, "Threat": 1, "Recommendation": 2}[x["category"]])


def persist_signals(db, sample, changes, insights, sentiment):
    for x in insights:
        db.execute("insert into strategic_recommendations values(?,?,?,?,?,?,?,?,?,?) on conflict do nothing",
                   (x["id"], now(), x["category"], x["title"], x["fact"], x["interpretation"], x["action"], x["confidence"], json.dumps(x["evidence"]), sample))
    signals = []
    for change in changes:
        if abs(change["percent"]) >= 3:
            signals.append(("Price movement", f'{change["competitor"]}: {change["product"]}', f'{change["percent"]:+.2f}% price change', "high", change["evidence"]))
        if change["availability_changed"]:
            signals.append(("Availability", change["product"], f'{change["competitor"]}: {change["availability"]}', "high", change["evidence"]))
        if change["offer_changed"]:
            signals.append(("Offer change", change["product"], change["offer"] or "Conditional offer removed", "medium", change["evidence"]))
    for x in insights:
        if x["category"] == "Opportunity":
            signals.append(("Opportunity", x["title"], x["action"], "medium", x["evidence"]))
    for theme in sentiment["themes"]:
        if theme["sentiment"] == "Negative" and theme["count"] >= 2:
            signals.append(("Review theme", f'{theme["competitor"]}: {theme["name"]}', f'{theme["count"]} negative review mentions in recorded sample', "medium", theme["evidence"]))
    for kind, title, detail, severity, sources in signals:
        key = stable_id("alert", kind, title, *[s["id"] for s in sources])
        db.execute("insert into alerts(id,created_at,kind,title,detail,severity,evidence_json,sample_data) values(?,?,?,?,?,?,?,?) on conflict do nothing",
                   (key, now(), kind, title, detail, severity, json.dumps(sources), sample))


def trends(rows):
    # Daily latest price for a single included listing per market/variant, then cheapest in-stock.
    daily = {}
    seen = set()
    for row in rows:
        date = row["observed_at"][:10]
        marker = (date, row["listing_id"])
        if marker in seen:
            continue
        seen.add(marker)
        if row["availability"] != "in_stock":
            continue
        key = (row["product_id"], date)
        market = row["competitor"]
        point = daily.setdefault(key, {"date": date})
        point[market] = min(point.get(market, float("inf")), row["price_paise"] / 100)
    by_product = defaultdict(list)
    for (pid, _), point in sorted(daily.items()):
        by_product[pid].append(point)
    return dict(by_product)


def workspace(db, sample):
    competitors = db.rows("select * from competitors order by name")
    products = db.rows("select * from products order by brand,model")
    rows = price_rows(db, sample)
    histories = defaultdict(list)
    for row in rows:
        histories[row["listing_id"]].append(row)
    latest = [history[0] for history in histories.values()]
    changes = change_events(histories)
    if rows:
        cutoff = datetime.fromisoformat(rows[0]["observed_at"]) - timedelta(days=7)
        week_histories = {key: [r for r in history if datetime.fromisoformat(r["observed_at"]) >= cutoff] for key, history in histories.items()}
        weekly_changes = change_events({key: [history[0], history[-1]] for key, history in week_histories.items() if len(history)>1})
    else:
        weekly_changes = []
    comparisons = compare_prices(latest, [p for p in products if p["active"]])
    review_data = review_rows(db, sample)
    sentiment = sentiment_summary(review_data)
    insights = recommendations(comparisons, changes, sentiment)
    persist_signals(db, sample, changes, insights, sentiment)
    alerts = db.rows("select * from alerts where sample_data=? order by acknowledged,created_at desc,id", (sample,))
    for alert in alerts:
        alert["evidence"] = json.loads(alert.pop("evidence_json"))
    scans = db.rows("select * from scan_history where sample_data=? order by completed_at desc limit 20", (sample,))
    wins = Counter(row["cheapest"] for row in comparisons if row["cheapest"])
    profiles = [{"name": c["name"], "pricing_wins": wins[c["name"]], "listings": sum(r["competitor"] == c["name"] for r in latest),
        "strengths": [t for t in sentiment["themes"] if t["competitor"] == c["name"] and t["sentiment"] == "Positive"][:4],
        "weaknesses": [t for t in sentiment["themes"] if t["competitor"] == c["name"] and t["sentiment"] == "Negative"][:4]} for c in competitors]
    return {"sample_data": bool(sample), "competitors": competitors, "products": products, "comparisons": comparisons,
        "price_trends": trends(rows), "changes": changes, "weekly_changes": weekly_changes, "sentiment": sentiment, "reviews": [dict(r, evidence=evidence(r)) for r in review_data],
        "insights": insights, "alerts": alerts, "scans": scans, "profiles": profiles,
        "metrics": {"competitors": sum(c["active"] for c in competitors), "products": sum(p["active"] for p in products),
                    "listings": len(latest), "price_changes": sum(c["difference"] != 0 for c in changes), "opportunities": sum(x["category"] == "Opportunity" for x in insights)},
        "swot": {"strengths": [{"title": f'{c["name"]}: {c["pricing_wins"]} price wins', "evidence": [l["evidence"] for x in comparisons if x["cheapest"] == c["name"] for l in x["listings"] if l["availability"] == "in_stock"]} for c in profiles if c["pricing_wins"]],
                 "weaknesses": [dict(t, title=f'{t["competitor"]}: {t["name"]} ({t["count"]} mentions)') for t in sentiment["themes"] if t["sentiment"] == "Negative"][:6],
                 "opportunities": [x for x in insights if x["category"] == "Opportunity"], "threats": [x for x in insights if x["category"] == "Threat"]}}
