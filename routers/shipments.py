from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.database import get_db

from core.config import (
    ADMIN,
    WAREHOUSE_MANAGER,
    DELIVERY_AGENT
)

from models.user import UserModel

from schemas.shipment_schema import (
    ShipmentCreate,
    ShipmentResponse,
    ShipmentStatusUpdate
)

from services.logistic_service import LogisticService
from services.auth_service import require_roles


router = APIRouter()


@router.post(
    "/",
    response_model=ShipmentResponse,
    status_code=201
)
def create_shipment(
    data: ShipmentCreate,
    db: Session = Depends(get_db),
    user: UserModel = Depends(
        require_roles(ADMIN, WAREHOUSE_MANAGER)
    )
):

    return LogisticService.create_shipment(db, data)


@router.get(
    "/",
    response_model=list[ShipmentResponse]
)
def get_shipments(
    db: Session = Depends(get_db),
    user: UserModel = Depends(
        require_roles(
            ADMIN,
            WAREHOUSE_MANAGER,
            DELIVERY_AGENT
        )
    )
):

    return LogisticService.get_all_shipments(db)


@router.get(
    "/track/{tracking_number}",
    response_model=ShipmentResponse
)
def track_shipment(
    tracking_number: str,
    db: Session = Depends(get_db),
    user: UserModel = Depends(
        require_roles(
            ADMIN,
            WAREHOUSE_MANAGER,
            DELIVERY_AGENT
        )
    )
):

    return LogisticService.track_shipment(
        db,
        tracking_number
    )


@router.get(
    "/{shipment_id}",
    response_model=ShipmentResponse
)
def get_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(
        require_roles(
            ADMIN,
            WAREHOUSE_MANAGER,
            DELIVERY_AGENT
        )
    )
):

    return LogisticService.get_shipment(
        db,
        shipment_id
    )


@router.patch(
    "/{shipment_id}/status",
    response_model=ShipmentResponse
)
def update_shipment_status(
    shipment_id: int,
    data: ShipmentStatusUpdate,
    db: Session = Depends(get_db),
    user: UserModel = Depends(
        require_roles(
            ADMIN,
            WAREHOUSE_MANAGER,
            DELIVERY_AGENT
        )
    )
):

    if user.role == DELIVERY_AGENT and data.status == "CANCELLED":
        raise HTTPException(
            status_code=403,
            detail="Delivery agents cannot cancel shipments"
        )

    return LogisticService.update_status(
        db,
        shipment_id,
        data.status
    )
