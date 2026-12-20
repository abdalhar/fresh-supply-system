from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import update

from models.product import ProductModel
from models.shipment import ShipmentModel
from schemas.shipment_schema import ShipmentCreate


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LogisticService:

    @staticmethod
    def create_shipment(
        db: Session,
        data: ShipmentCreate
    ):

        product = db.get(ProductModel, data.product_id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        if product.expiry_date <= utc_now():
            raise HTTPException(
                status_code=400,
                detail="Cannot ship an expired product"
            )

        result = db.execute(
            update(ProductModel)
            .where(
                ProductModel.id == data.product_id,
                ProductModel.quantity >= data.quantity,
                ProductModel.expiry_date > utc_now()
            )
            .values(
                quantity=ProductModel.quantity - data.quantity
            )
        )

        if result.rowcount != 1:
            db.rollback()

            raise HTTPException(
                status_code=400,
                detail="Insufficient stock or expired product"
            )

        shipment = ShipmentModel(
            tracking_number="FS-" + uuid4().hex.upper(),
            product_id=data.product_id,
            quantity=data.quantity,
            destination=data.destination,
            status="PENDING"
        )

        try:
            db.add(shipment)
            db.commit()
            db.refresh(shipment)

        except Exception:
            db.rollback()
            raise

        return shipment

    @staticmethod
    def get_all_shipments(db: Session):

        return db.query(ShipmentModel).order_by(
            ShipmentModel.id.desc()
        ).all()

    @staticmethod
    def get_shipment(
        db: Session,
        shipment_id: int
    ):

        shipment = db.get(ShipmentModel, shipment_id)

        if not shipment:
            raise HTTPException(
                status_code=404,
                detail="Shipment not found"
            )

        return shipment

    @staticmethod
    def track_shipment(
        db: Session,
        tracking_number: str
    ):

        shipment = db.query(ShipmentModel).filter(
            ShipmentModel.tracking_number == tracking_number
        ).first()

        if not shipment:
            raise HTTPException(
                status_code=404,
                detail="Invalid tracking number"
            )

        return shipment

    @staticmethod
    def update_status(
        db: Session,
        shipment_id: int,
        new_status: str
    ):

        shipment = LogisticService.get_shipment(
            db,
            shipment_id
        )

        allowed_transitions = {
            "PENDING": ["IN_TRANSIT", "CANCELLED"],
            "IN_TRANSIT": ["DELIVERED"],
            "DELIVERED": [],
            "CANCELLED": []
        }

        current_status = shipment.status

        if new_status not in allowed_transitions.get(
            current_status, []
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot change shipment status "
                    f"from {current_status} to {new_status}"
                )
            )

        if new_status == "IN_TRANSIT":
            product = db.get(ProductModel, shipment.product_id)

            if not product or product.expiry_date <= utc_now():
                raise HTTPException(
                    status_code=400,
                    detail="Product is missing or expired"
                )

        result = db.execute(
            update(ShipmentModel)
            .where(
                ShipmentModel.id == shipment_id,
                ShipmentModel.status == current_status
            )
            .values(
                status=new_status,
                updated_at=utc_now()
            )
        )

        if result.rowcount != 1:
            db.rollback()

            raise HTTPException(
                status_code=409,
                detail="Shipment status was already updated"
            )

        if new_status == "CANCELLED":

            restored = db.execute(
                update(ProductModel)
                .where(
                    ProductModel.id == shipment.product_id
                )
                .values(
                    quantity=(
                        ProductModel.quantity + shipment.quantity
                    )
                )
            )

            if restored.rowcount != 1:
                db.rollback()

                raise HTTPException(
                    status_code=409,
                    detail="Unable to restore product stock"
                )

        try:
            db.commit()
            db.refresh(shipment)

        except Exception:
            db.rollback()
            raise

        return shipment
