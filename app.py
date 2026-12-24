"""A read-only fulfillment API. The identity adapter fails closed by default."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field


class Role(StrEnum):
    PACKER = "packer"
    DISPATCHER = "dispatcher"


@dataclass(frozen=True)
class Staff:
    warehouse: str
    role: Role


@dataclass(frozen=True)
class Order:
    number: int
    warehouse: str
    sku: str
    units: int
    destination: str
    internal_note: str


ORDERS = {
    1042: Order(1042, "north", "BOX-8", 3, "Demo depot C", "Internal QA only"),
    1043: Order(1043, "south", "BAG-2", 1, "Demo depot A", "Review at shift end"),
}


class PickList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: int
    sku: str
    units: int = Field(gt=0)


class DispatchLabel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: int
    destination: str


def current_staff() -> Staff:
    """Production integrations must supply an identity from a trusted provider."""
    raise HTTPException(401, "Sign-in required", headers={"WWW-Authenticate": "Bearer"})


def assigned_order(
    number: int, staff: Annotated[Staff, Depends(current_staff)]
) -> Order:
    order = ORDERS.get(number)
    if order is None or order.warehouse != staff.warehouse:
        raise HTTPException(404, "Order unavailable")
    return order


app = FastAPI(title="Warehouse views", version="1.0.0", docs_url=None, redoc_url=None)


@app.middleware("http")
async def prevent_storage(request, call_next) -> Response:
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/orders/{number}/pick-list")
def pick_list(
    staff: Annotated[Staff, Depends(current_staff)],
    order: Annotated[Order, Depends(assigned_order)],
) -> PickList:
    if staff.role != Role.PACKER:
        raise HTTPException(403, "Role unavailable for this task")
    return PickList(number=order.number, sku=order.sku, units=order.units)


@app.get("/orders/{number}/label")
def label(
    staff: Annotated[Staff, Depends(current_staff)],
    order: Annotated[Order, Depends(assigned_order)],
) -> DispatchLabel:
    if staff.role != Role.DISPATCHER:
        raise HTTPException(403, "Role unavailable for this task")
    return DispatchLabel(number=order.number, destination=order.destination)
