from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from models.product import ProductModel
from models.inspection import InspectionModel

from services.inventory_service import InventoryService


class QualityService:

    @staticmethod
    def inspect_temperature(
        db: Session,
        product_id: int,
        current_temp: float
    ):

        result = InventoryService.audit_storage_conditions(
            db,
            product_id,
            current_temp
        )

        product = db.get(ProductModel, product_id)

        inspection = InspectionModel(
            product_id=product_id,
            current_temperature=current_temp,
            max_temperature=product.max_temperature,
            status=result["status"]
        )

        db.add(inspection)
        db.commit()
        db.refresh(inspection)

        return {
            "inspection_id": inspection.id,
            "product_id": product.id,
            "product_name": product.name,
            "max_allowed": product.max_temperature,
            "inspected_at": inspection.inspected_at,
            **result
        }

    @staticmethod
    def get_inspection_history(
        db: Session,
        product_id: int
    ):

        product = db.get(ProductModel, product_id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return db.query(InspectionModel).filter(
            InspectionModel.product_id == product_id
        ).order_by(
            InspectionModel.id.desc()
        ).all()

    @staticmethod
    def generate_damage_report(db: Session):

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        products = db.query(ProductModel).all()

        alerts = dict(
            db.query(
                InspectionModel.product_id,
                func.count(InspectionModel.id)
            ).filter(
                InspectionModel.status == "ALERT"
            ).group_by(
                InspectionModel.product_id
            ).all()
        )

        damaged_products = []

        expired_count = 0
        temperature_alert_count = 0
        affected_quantity = 0

        for product in products:

            reasons = []

            expired = product.expiry_date <= now

            alert_count = alerts.get(product.id, 0)

            if expired:
                reasons.append("Expired product")
                expired_count += 1

            if alert_count > 0:
                reasons.append(
                    "Temperature limit exceeded"
                )
                temperature_alert_count += 1

            if reasons:

                affected_quantity += product.quantity

                damaged_products.append({
                    "product_id": product.id,
                    "sku": product.sku,
                    "product_name": product.name,
                    "category": product.category,
                    "current_quantity": product.quantity,
                    "expiry_date": product.expiry_date,
                    "max_temperature": product.max_temperature,
                    "temperature_alerts": alert_count,
                    "status": (
                        "EXPIRED"
                        if expired
                        else "REQUIRES_REVIEW"
                    ),
                    "reasons": reasons
                })

        return {
            "generated_at": now,
            "total_products": len(products),
            "affected_products": len(damaged_products),
            "expired_products": expired_count,
            "products_with_temperature_alerts":
                temperature_alert_count,
            "affected_stock_quantity": affected_quantity,
            "details": damaged_products
        }
