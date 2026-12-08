import json

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.copilot import intents

router = APIRouter()


def _event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data, default=str)}\n\n"


@router.get("/copilot/ask", tags=["Copilot"])
def ask(q: str = Query(..., max_length=200)) -> StreamingResponse:
    """Server-sent events. A fixed query runs and its rows stream out. Refusals arrive as an 'error' event."""

    def stream():
        try:
            result = intents.run(q)
        except intents.Refused as exc:
            yield _event("error", {"message": str(exc)})
            return
        yield _event("intent", {"name": result["intent"], "description": result["description"], "sql": result["sql"], "columns": result["columns"]})
        for row in result["rows"]:
            yield _event("row", row)
        yield _event("done", {"row_count": len(result["rows"]), "note": "Matched a fixed query. No model generated this SQL."})

    return StreamingResponse(stream(), media_type="text/event-stream")
