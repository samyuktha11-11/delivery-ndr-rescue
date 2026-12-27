"""Delivery NDR Rescue - FastAPI application."""
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.tms_client import TMSClient
from backend.conversation import conversations, router as conversation_router

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
DEMO_NDR = [
    {"ndr_id": "NDR-DEMO-001", "awb": "DLV100001", "brand": "Wakefit", "reason_code": "CUSTOMER_NOT_REACHABLE", "courier_remark": "Phone switched off, no answer at door", "attempt_no": 2, "attempted_at": "2026-12-26T10:30:00Z", "payment_mode": "COD", "cod_amount": 399, "customer": {"name": "Kavya Sharma", "phone": "XXXXXX1521"}, "status": "open"},
    {"ndr_id": "NDR-DEMO-002", "awb": "DLV100002", "brand": "Myntra", "reason_code": "ADDRESS_INCOMPLETE", "courier_remark": "House number missing", "attempt_no": 1, "attempted_at": "2026-12-26T12:15:00Z", "payment_mode": "Prepaid", "cod_amount": 0, "customer": {"name": "Arjun Rao", "phone": "XXXXXX4482"}, "status": "open"},
    {"ndr_id": "NDR-DEMO-003", "awb": "DLV100003", "brand": "Ajio", "reason_code": "CUSTOMER_REFUSED", "courier_remark": "Customer declined parcel", "attempt_no": 1, "attempted_at": "2026-12-25T09:10:00Z", "payment_mode": "COD", "cod_amount": 799, "customer": {"name": "Meera Patel", "phone": "XXXXXX9021"}, "status": "open"},
    {"ndr_id": "NDR-DEMO-004", "awb": "DLV100004", "brand": "Boat", "reason_code": "CUSTOMER_NOT_REACHABLE", "courier_remark": "No response on call", "attempt_no": 1, "attempted_at": "2026-12-24T15:40:00Z", "payment_mode": "Prepaid", "cod_amount": 0, "customer": {"name": "Rahul Kumar", "phone": "XXXXXX7710"}, "status": "closed"},
]

app = FastAPI(title="Delivery NDR Rescue", description="Failed-delivery recovery dashboard and customer conversation API", version="1.1.0")
app.include_router(conversation_router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat(), "mode": os.getenv("TMS_MODE", "demo").lower()}

@app.get("/api/ndr", tags=["NDR"])
async def get_ndr_events(
    status: Literal["open", "closed"] = "open",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=50),
):
    mode = os.getenv("TMS_MODE", "demo").lower()
    if mode == "demo":
        filtered = [item for item in DEMO_NDR if item["status"] == status]
        start = (page - 1) * page_size
        return {"success": True, "mode": "demo", "status": status, "page": page, "page_size": page_size, "total": len(filtered), "data": {"data": filtered[start:start + page_size]}}
    try:
        tms = TMSClient()
        records = await tms.get("/v1/ndr", params={"status": status, "page": page, "page_size": page_size})
        return {"success": True, "mode": "tms", "status": status, "page": page, "page_size": page_size, "data": records}
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail="TMS API returned an error. Check TMS credentials and endpoint configuration.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="Unable to connect to TMS server.") from exc

@app.get("/api/summary", tags=["Dashboard"])
def dashboard_summary():
    open_items = [x for x in DEMO_NDR if x["status"] == "open"]
    closed_items = [x for x in DEMO_NDR if x["status"] == "closed"]
    wanted = {"reattempt_requested", "address_submitted_for_review", "prepaid_requested"}
    requested = {c["shipment_id"] for c in conversations.values() if c["outcome"] in wanted}
    return {"open": len(open_items), "closed": len(closed_items), "total": len(DEMO_NDR), "recovery_requested": len(requested), "mode": os.getenv("TMS_MODE", "demo").lower()}

@app.get("/api/ai-status", tags=["AI"])
def ai_status():
    return {
        "available": True,
        "engine": "rules-based",
        "mode": "demo",
        "paid_ai_required": False,
        "api_key_configured": bool(os.getenv("AI_API_KEY")),
        "note": "Customer recovery conversations use local rules and templates; no OpenAI request or credits are required.",
    }


@app.get("/ai-test", tags=["AI"])
def ai_test():
    return {
        "success": True,
        "ai_status": "demo",
        "engine": "rules-based",
        "message": "Customer recovery assistant is ready in demo mode.",
        "paid_ai_required": False,
        "note": "This endpoint does not call the OpenAI API.",
    }



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
