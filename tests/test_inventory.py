import pytest

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from fastapi import HTTPException
from pydantic import ValidationError

from core.database import Base

from models.product import ProductModel
from models.inspection import InspectionModel

from schemas.product_schema import ProductCreate

from services.inventory_service import InventoryService
from services.quality_service import QualityService


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    Session = sessionmaker(bind=engine)

    session = Session()

    yield session

    session.close()
    engine.dispose()


def product_data(**changes):

    data = {
        "sku": "MILK-001",
        "name": "Fresh Milk",
        "category": "Dairy",
        "quantity": 100,
        "max_temperature": 5,
        "expiry_date": (
            datetime.now(timezone.utc).replace(tzinfo=None)
            + timedelta(days=30)
        )
    }

    data.update(changes)

    return ProductCreate(**data)


def test_register_product(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    assert product.id is not None
    assert product.quantity == 100


def test_duplicate_sku(db):

    InventoryService.register_product(
        db,
        product_data()
    )

    with pytest.raises(HTTPException) as error:

        InventoryService.register_product(
            db,
            product_data()
        )

    assert error.value.status_code == 400


def test_negative_quantity():

    with pytest.raises(ValidationError):

        product_data(quantity=-10)


def test_expired_product_registration():

    with pytest.raises(ValidationError):

        product_data(
            expiry_date=(
                datetime.now(timezone.utc)
                - timedelta(days=1)
            )
        )


def test_normal_temperature(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    result = QualityService.inspect_temperature(
        db,
        product.id,
        3
    )

    assert result["status"] == "NORMAL"


def test_temperature_at_limit(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    result = QualityService.inspect_temperature(
        db,
        product.id,
        5
    )

    assert result["status"] == "NORMAL"


def test_high_temperature(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    result = QualityService.inspect_temperature(
        db,
        product.id,
        10
    )

    assert result["status"] == "ALERT"


def test_missing_product(db):

    with pytest.raises(HTTPException) as error:

        QualityService.inspect_temperature(
            db,
            999,
            10
        )

    assert error.value.status_code == 404


def test_inspection_history(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    QualityService.inspect_temperature(
        db, product.id, 3
    )

    QualityService.inspect_temperature(
        db, product.id, 8
    )

    history = QualityService.get_inspection_history(
        db,
        product.id
    )

    assert len(history) == 2
    assert history[0].status == "ALERT"


def test_damage_report_temperature(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    QualityService.inspect_temperature(
        db,
        product.id,
        12
    )

    report = QualityService.generate_damage_report(db)

    assert report["affected_products"] == 1
    assert report["products_with_temperature_alerts"] == 1
    assert report["affected_stock_quantity"] == 100


def test_damage_report_expired_product(db):

    product = InventoryService.register_product(
        db,
        product_data()
    )

    product.expiry_date = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(days=1)
    )

    db.commit()

    report = QualityService.generate_damage_report(db)

    assert report["expired_products"] == 1
    assert report["details"][0]["status"] == "EXPIRED"


def test_damage_report_healthy_products(db):

    InventoryService.register_product(
        db,
        product_data()
    )

    report = QualityService.generate_damage_report(db)

    assert report["affected_products"] == 0
    assert report["affected_stock_quantity"] == 0
