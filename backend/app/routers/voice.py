"""Voice API with shop- and session-scoped action reviews."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import StringConstraints, ValidationError

from app.operation_schemas import Id, OperationInput
from app.routers.operations import OperationRoute, ShopId, shop_connection
from app.security import session_token, token_hash
from app.shop_operations import digest, product_row
from app.voice_parser import LOCALES, load_catalogue, parse_command
from app.voice_service import (
    alias_preview, alias_rows, business_error, clear_pending, finalize, interpret, load_state, response, save_state,
)

router = APIRouter(prefix="/api", tags=["voice"], route_class=OperationRoute)
Token = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{12,100}$")]
Locale = Literal["ta-IN", "en-IN", "ml-IN", "te-IN", "kn-IN", "hi-IN"]


class VoiceTurn(OperationInput):
    conversation_id: Token
    event_id: Token
    locale: Locale


class Transcript(VoiceTurn):
    transcript: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    action_id: Token | None = None
    selected_product_id: Id | None = None


class Confirmation(VoiceTurn):
    action_id: Token


class Cancellation(VoiceTurn):
    action_id: Token | None = None


class AliasProposal(VoiceTurn):
    alias: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=72)]


def voice_owner(conn, request: Request, shop: int) -> str:
    is_demo = conn.execute("SELECT is_demo FROM shops WHERE id = ?", (shop,)).fetchone()[0]
    token = request.headers.get("X-KadaiOS-Demo-Session") if is_demo else session_token(request)
    if not token:
        raise HTTPException(401, "UNAUTHORIZED")
    return token_hash(token)


def turn(request: Request, shop: int, payload: VoiceTurn, operation, **context) -> dict:
    with shop_connection(request, shop, write=True) as conn:
        owner = voice_owner(conn, request, shop)
        state = load_state(conn, shop, owner, payload.conversation_id)
        events = state.setdefault("events", {})
        request_hash = digest({"kind": request.url.path, "input": payload.model_dump(), **context})
        cached = events.get(payload.event_id)
        if cached:
            if request_hash != cached["request"]:
                raise HTTPException(409, "DUPLICATE_OPERATION")
            return cached["result"]
        result = operation(conn, state)
        events[payload.event_id] = {"request": request_hash, "result": result}
        while len(events) > 12:
            events.pop(next(iter(events)))
        save_state(conn, shop, owner, payload.conversation_id, state)
        return result


@router.get("/voice/capabilities")
def capabilities():
    return {"text_locales": LOCALES, "parser": "deterministic", "registration_required_for_demo": False,
            "recognition": ["platform", "keyboard_dictation"], "synthesis": "platform",
            "microphone_and_voices_depend_on_device": True}


@router.post("/voice/interpret")
def voice_interpret(payload: Transcript, request: Request, shop_id: ShopId):
    if not payload.transcript and payload.selected_product_id is None:
        raise HTTPException(422, "INVALID_INPUT")

    def handle(conn, state):
        catalogue = load_catalogue(conn, shop_id)
        command = parse_command(payload.transcript, payload.locale, catalogue,
                                in_bill=state.get("draft", {}).get("kind") == "bill")
        try:
            return interpret(conn, shop_id, state, command, catalogue, action_id=payload.action_id,
                             selected=payload.selected_product_id)
        except (HTTPException, ValidationError) as exc:
            return business_error(command, exc.detail if isinstance(exc, HTTPException) else "INVALID_INPUT")
    return turn(request, shop_id, payload, handle)


@router.post("/voice/confirm")
def voice_confirm(payload: Confirmation, request: Request, shop_id: ShopId):
    command = parse_command("confirm", payload.locale)
    return turn(request, shop_id, payload, lambda conn, state: finalize(conn, shop_id, state, command, payload.action_id))


@router.post("/voice/cancel")
def voice_cancel(payload: Cancellation, request: Request, shop_id: ShopId):
    command = parse_command("cancel", payload.locale)

    def handle(conn, state):
        action = state.get("action")
        if payload.action_id and (not action or action["id"] != payload.action_id):
            return response(command, "expired", status="error", error="STALE_ACTION")
        clear_pending(state)
        return response(command, "cancelled", status="cancelled")
    return turn(request, shop_id, payload, handle)


@router.get("/products/{product_id}/aliases")
def product_aliases(product_id: int, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        return alias_rows(conn, shop_id, product_id)


@router.post("/products/{product_id}/aliases")
def propose_alias(product_id: int, payload: AliasProposal, request: Request, shop_id: ShopId):
    command = parse_command("", payload.locale)
    command.intent = "LEARN_ALIAS"

    def handle(conn, state):
        clear_pending(state)
        return alias_preview(conn, shop_id, state, command, product_id, payload.alias)
    return turn(request, shop_id, payload, handle, product_id=product_id)


@router.delete("/products/{product_id}/aliases/{alias_id}", status_code=204)
def delete_alias(product_id: int, alias_id: int, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        product_row(conn, shop_id, product_id, active=False)
        conn.execute("DELETE FROM product_aliases WHERE id=? AND shop_id=? AND product_id=?",
                     (alias_id, shop_id, product_id))
    return Response(status_code=204)
