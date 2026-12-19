from backend.schemas.dashboard import DashboardResponse, Insight, Metric, PricePoint
from backend.config.settings import get_settings
from backend.services.analysis import workspace
from backend.services.storage import database


def get_dashboard() -> DashboardResponse:
    """Compatibility endpoint derived from the same evidence store as the workspace."""
    with database() as db:
        data = workspace(db, int(get_settings().data_mode == "demo"))
    m = data["metrics"]
    points = next(iter(data["price_trends"].values()), [])
    return DashboardResponse(sample_data=data["sample_data"], last_scan=data["scans"][0]["completed_at"] if data["scans"] else "No scans",
        metrics=[Metric(label=label, value=str(m[key]), change="Recorded observations", tone=tone) for label,key,tone in [
            ("Competitors","competitors","cyan"),("Products tracked","products","violet"),("Price changes","price_changes","amber"),("Opportunities","opportunities","emerald")]],
        price_trend=[PricePoint(date=p["date"], amazon=int(p["Amazon India"]), flipkart=int(p["Flipkart"])) for p in points if "Amazon India" in p and "Flipkart" in p],
        insights=[Insight(title=x["title"], summary=x["interpretation"], confidence=x["confidence"], category=x["category"]) for x in data["insights"]])
