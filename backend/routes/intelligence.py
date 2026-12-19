
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config.settings import get_settings
from backend.models.observations import (
    CompetitorInput,
    ImportBatch,
    ProductInput,
    Question,
)
from backend.services.analysis import (
    evidence,
    price_rows,
    review_rows,
    workspace,
)
from backend.services.collection import (
    add_competitor,
    add_product,
    ingest,
    scan,
    search_sources,
)
from backend.services.intelligence import answer_question, build_report
from backend.services.hindsight_service import (
    store_memory,
    search_memory,
    reflect_memory,
    close_hindsight_client,
)
from backend.services.storage import database

router = APIRouter(tags=["Intelligence"])


def sample_mode():
    return int(get_settings().data_mode == "demo")


class ActiveInput(BaseModel):
    active: bool


class SearchInput(BaseModel):
    query: str = Field(min_length=3, max_length=250)



def persist_scan_memories(result: dict):
    """
    Store newly collected observations and reviews in Hindsight.
    """
    memory_items = result.pop("memory_items", [])

    # DEBUG: Check what the scan collected
    print("NEW MEMORY ITEMS:", len(memory_items))
    print("SCAN INSERTED COUNT:", result.get("inserted_count"))

    result["memory_stored_count"] = 0

    settings = get_settings()
    if not settings.hindsight_api_key or not settings.hindsight_bank_id:
        result["memory_storage_status"] = "not_configured"
        return result

    if not memory_items:
        result["memory_storage_status"] = "no_new_observations"
        return result

    stored_count = 0
    errors = 0

    try:
        for item in memory_items:
            try:
                is_sample = item.get("sample_data", False)

                source_label = (
                    "DEMO / SYNTHETIC DATA"
                    if is_sample
                    else "Imported observation"
                )

                if item["type"] == "price":
                    content = (
                        f"{source_label}. Price observation: "
                        f"Competitor: {item.get('competitor', 'Unknown')}; "
                        f"Product: {item.get('brand', '')} "
                        f"{item.get('model', '')}; "
                        f"RAM: {item.get('ram_gb', 'Unknown')} GB; "
                        f"Storage: {item.get('storage_gb', 'Unknown')} GB; "
                        f"Price: INR {item.get('price', 'Unknown')}; "
                        f"MRP: {item.get('mrp', 'Unknown')}; "
                        f"Availability: {item.get('availability', 'Unknown')}; "
                        f"Offer: {item.get('offer', 'None')}; "
                        f"Observed at: {item.get('observed_at', 'Unknown')}; "
                        f"Source: {item.get('source_url', 'Unknown')}"
                    )

                elif item["type"] == "review":
                    content = (
                        f"{source_label}. Customer review: "
                        f"Competitor: {item.get('competitor', 'Unknown')}; "
                        f"Product: {item.get('brand', '')} "
                        f"{item.get('model', '')}; "
                        f"Rating: {item.get('rating', 'Unknown')}/5; "
                        f"Review: {item.get('review', '')}; "
                        f"Observed at: {item.get('observed_at', 'Unknown')}; "
                        f"Source: {item.get('source_url', 'Unknown')}"
                    )
                else:
                    continue

                store_memory(
                    content=content,
                    context="MarketIntel AI competitive intelligence history",
                )

                stored_count += 1
                print("HINDSIGHT MEMORY STORED:", item["type"])

            except Exception as memory_error:
                errors += 1
                print("Hindsight storage error:", memory_error)

    finally:
        try:
            close_hindsight_client()
        except Exception as close_error:
            print("Hindsight cleanup error:", close_error)

    result["memory_stored_count"] = stored_count

    if errors == 0:
        result["memory_storage_status"] = "success"
    elif stored_count > 0:
        result["memory_storage_status"] = "partial_failure"
    else:
        result["memory_storage_status"] = "failed"

    print("TOTAL MEMORIES STORED:", stored_count)

    return result


@router.get("/workspace")
def get_workspace():
    with database() as db:
        return workspace(db, sample_mode())


@router.post("/competitors", status_code=201)
def create_competitor(item: CompetitorInput):
    with database() as db:
        return add_competitor(db, item)


@router.post("/products", status_code=201)
def create_product(item: ProductInput):
    with database() as db:
        return add_product(db, item)


@router.patch("/competitors/{item_id}")
def update_competitor(item_id: str, item: ActiveInput):
    with database() as db:
        if not db.execute(
            "update competitors set active=? where id=?",
            (int(item.active), item_id),
        ).rowcount:
            raise HTTPException(404, "Competitor not found")

    return {"id": item_id, "active": item.active}


@router.patch("/products/{item_id}")
def update_product(item_id: str, item: ActiveInput):
    with database() as db:
        if not db.execute(
            "update products set active=? where id=?",
            (int(item.active), item_id),
        ).rowcount:
            raise HTTPException(404, "Product not found")

    return {"id": item_id, "active": item.active}


@router.post("/import")
def import_observations(batch: ImportBatch):
    try:
        with database() as db:
            result = ingest(
                db,
                batch,
                bool(sample_mode()),
                "manual import",
            )
            workspace(db, sample_mode())

        return persist_scan_memories(result)

    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/scans")
def run_scan():
    try:
        with database() as db:
            result = scan(db, get_settings().data_mode)
            workspace(db, sample_mode())

        return persist_scan_memories(result)

    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    except httpx.HTTPError as exc:
        raise HTTPException(
            502,
            "The authorized data source did not respond successfully",
        ) from exc


@router.post("/sources/search")
def discover_sources(item: SearchInput):
    try:
        return {
            "results": search_sources(item.query),
            "notice": (
                "Search leads require observation verification before import."
            ),
        }

    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    except httpx.HTTPError as exc:
        raise HTTPException(502, "Source discovery failed") from exc


@router.patch("/alerts/{alert_id}")
def acknowledge_alert(alert_id: str, item: ActiveInput):
    with database() as db:
        if not db.execute(
            "update alerts set acknowledged=? "
            "where id=? and sample_data=?",
            (int(item.active), alert_id, sample_mode()),
        ).rowcount:
            raise HTTPException(404, "Alert not found")

    return {"acknowledged": item.active}


@router.get("/evidence/{evidence_id}")
def get_evidence(evidence_id: str):
    with database() as db:
        rows = price_rows(db, sample_mode()) + review_rows(db, sample_mode())

        row = next(
            (r for r in rows if r["id"] == evidence_id),
            None,
        )

        if row is None:
            raise HTTPException(404, "Evidence not found")

        return evidence(row)


@router.post("/ask")
def ask(item: Question):
    try:
        with database() as db:
            data = workspace(db, sample_mode())

        result = answer_question(
            item.question,
            data,
            item.use_llm,
        )

        memories = []
        memory_insight = ""

        try:
            memories = search_memory(item.question)

            if memories:
                context = "\n".join(
                    memory["text"] for memory in memories
                )

                memory_insight = reflect_memory(
                    query=(
                        "Answer this competitive intelligence question "
                        "using the historical memories: "
                        f"{item.question}"
                    ),
                    context=context,
                )

        except Exception as memory_error:
            print("Hindsight retrieval error:", memory_error)

        finally:
            try:
                close_hindsight_client()
            except Exception as close_error:
                print("Hindsight cleanup error:", close_error)

        result["historical_memories"] = memories
        result["memory_insight"] = memory_insight
        result["memory_enabled"] = bool(memories or memory_insight)

        return result

    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            502,
            "AI provider could not produce a validated response",
        ) from exc


@router.get("/reports")
def list_reports():
    with database() as db:
        return db.rows(
            "select * from intelligence_reports "
            "where sample_data=? order by created_at desc",
            (sample_mode(),),
        )


@router.post("/reports", status_code=201)
def create_report():
    with database() as db:
        if get_settings().app_env == "public_demo":
            count = db.one(
                "select count(*) as n from intelligence_reports "
                "where sample_data=1"
            )["n"]

            if count >= 25:
                return db.one(
                    "select * from intelligence_reports "
                    "where sample_data=1 "
                    "order by created_at desc limit 1"
                )

        return build_report(db, workspace(db, sample_mode()))


@router.get("/settings")
def get_configuration():
    settings = get_settings()

    return {
        "data_mode": settings.data_mode,
        "public_demo": settings.app_env == "public_demo",
        "database": (
            "PostgreSQL" if settings.database_url else "SQLite"
        ),
        "llm_configured": bool(settings.llm_api_key),
        "llm_model": settings.llm_model,
        "search_configured": bool(settings.brave_api_key),
        "feed_configured": bool(settings.permitted_feed_url),
    }
