"""HTTP API of the desk. Every call needs the token."""

from __future__ import annotations

import hmac
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .desk import Desk, Undecided, Unknown
from .llm import Model
from .register import Register


class Request(BaseModel):
    customer: str = Field(pattern=r"^[\w-]{1,40}$")
    decided: dict[str, bool] = {}


def create(desk: Desk, token: str) -> FastAPI:
    if len(token) < 16:
        raise ValueError("the token needs 16 characters or more")
    app = FastAPI(title="Erasure desk")

    def allowed(authorization: str = Header("")) -> None:
        if not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
            raise HTTPException(401, "token missing or wrong")

    @app.get("/health")
    def health() -> dict:
        return {"ok": True}

    @app.post("/erasures/preview", dependencies=[Depends(allowed)])
    def preview(request: Request) -> dict:
        try:
            return desk.preview(request.customer)
        except Unknown:
            raise HTTPException(404, "there is no such customer") from None

    @app.post("/erasures", dependencies=[Depends(allowed)])
    def erase(request: Request) -> dict:
        try:
            return desk.erase(request.customer, request.decided)
        except Unknown:
            raise HTTPException(404, "there is no such customer") from None
        except Undecided as doubt:
            raise HTTPException(409, {"decide first": doubt.notes}) from None

    @app.post("/backups/restored", dependencies=[Depends(allowed)])
    def restored() -> list[dict]:
        return desk.restored()

    @app.post("/certificates/check", dependencies=[Depends(allowed)])
    def check(certificate: dict) -> dict:
        return {"valid": desk.register.valid(certificate)}

    return app


def from_environment() -> FastAPI:
    """ERASURE_KEY and ERASURE_TOKEN are needed. ERASURE_MODEL, the address of an OpenAI-style server such as llama-server, is optional."""
    register = Register(os.environ["ERASURE_KEY"].encode(), Path(os.environ.get("ERASURE_REGISTER", "register.jsonl")))
    model = Model(os.environ["ERASURE_MODEL"], "local") if os.environ.get("ERASURE_MODEL") else None
    return create(Desk(Path(os.environ.get("ERASURE_DATABASE", "company.db")), register, model), os.environ["ERASURE_TOKEN"])
