from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.database import get_db
from core.config import ADMIN, WAREHOUSE_MANAGER

from models.product import ProductModel
from models.user import UserModel

from schemas.product_schema import (
    ProductCreate,
    ProductResponse,
    TemperatureCheck
)

from services.inventory_service import InventoryService
from services.quality_service import QualityService
from services.auth_service import require_roles


router = APIRouter()


inventory_access = require_roles(
    ADMIN,
    WAREHOUSE_MANAGER
)


@router.post(
    "/products",
    response_model=ProductResponse,
    status_code=201
)
def register_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    return InventoryService.register_product(
        db,
        data
    )


@router.get(
    "/products",
    response_model=list[ProductResponse]
)
def get_products(
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    return db.query(ProductModel).order_by(
        ProductModel.id.desc()
    ).all()


@router.get(
    "/products/{product_id}",
    response_model=ProductResponse
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    product = db.get(ProductModel, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


@router.post("/products/{product_id}/temperature")
def check_temperature(
    product_id: int,
    data: TemperatureCheck,
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    return QualityService.inspect_temperature(
        db,
        product_id,
        data.current_temp
    )


@router.get("/products/{product_id}/inspections")
def inspection_history(
    product_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    return QualityService.get_inspection_history(
        db,
        product_id
    )


@router.get("/damage-report")
def damage_report(
    db: Session = Depends(get_db),
    user: UserModel = Depends(inventory_access)
):

    return QualityService.generate_damage_report(db)
