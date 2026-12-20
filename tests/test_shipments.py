import pytest

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pydantic import ValidationError

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from core.database import Base

from models.product import ProductModel
from models.shipment import ShipmentModel

from schemas.shipment_schema import ShipmentCreate

from services.logistic_service import LogisticService


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    product = ProductModel(
        sku="MILK-001",
        name="Fresh Milk",
        category="Dairy",
        quantity=100,
        max_temperature=5,
        expiry_date=(
            datetime.now(timezone.utc).replace(tzinfo=None)
            + timedelta(days=30)
        )
    )

    session.add(product)
    session.commit()

    yield session

    session.close()
    engine.dispose()


def shipment_data(quantity=20, product_id=1):

    return ShipmentCreate(
        product_id=product_id,
        quantity=quantity,
        destination="Riyadh Distribution Center"
    )


def test_create_shipment(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    assert shipment.id is not None
    assert shipment.status == "PENDING"
    assert shipment.tracking_number.startswith("FS-")


def test_stock_deduction(db):

    LogisticService.create_shipment(
        db,
        shipment_data(30)
    )

    product = db.get(ProductModel, 1)

    assert product.quantity == 70


def test_insufficient_stock(db):

    with pytest.raises(HTTPException) as error:

        LogisticService.create_shipment(
            db,
            shipment_data(150)
        )

    assert error.value.status_code == 400
    assert db.get(ProductModel, 1).quantity == 100


def test_product_not_found(db):

    with pytest.raises(HTTPException) as error:

        LogisticService.create_shipment(
            db,
            shipment_data(product_id=999)
        )

    assert error.value.status_code == 404


def test_negative_quantity():

    with pytest.raises(ValidationError):

        shipment_data(-10)


def test_zero_quantity():

    with pytest.raises(ValidationError):

        shipment_data(0)


def test_track_shipment(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    result = LogisticService.track_shipment(
        db,
        shipment.tracking_number
    )

    assert result.id == shipment.id


def test_invalid_tracking_number(db):

    with pytest.raises(HTTPException) as error:

        LogisticService.track_shipment(
            db,
            "INVALID-123"
        )

    assert error.value.status_code == 404


def test_update_shipment_status(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    result = LogisticService.update_status(
        db,
        shipment.id,
        "IN_TRANSIT"
    )

    assert result.status == "IN_TRANSIT"


def test_deliver_shipment(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    LogisticService.update_status(
        db,
        shipment.id,
        "IN_TRANSIT"
    )

    result = LogisticService.update_status(
        db,
        shipment.id,
        "DELIVERED"
    )

    assert result.status == "DELIVERED"


def test_cancel_shipment_restores_stock(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data(40)
    )

    assert db.get(ProductModel, 1).quantity == 60

    result = LogisticService.update_status(
        db,
        shipment.id,
        "CANCELLED"
    )

    assert result.status == "CANCELLED"
    assert db.get(ProductModel, 1).quantity == 100


def test_invalid_status_transition(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    with pytest.raises(HTTPException) as error:

        LogisticService.update_status(
            db,
            shipment.id,
            "DELIVERED"
        )

    assert error.value.status_code == 400


def test_expired_product(db):

    product = db.get(ProductModel, 1)

    product.expiry_date = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(days=1)
    )

    db.commit()

    with pytest.raises(HTTPException) as error:

        LogisticService.create_shipment(
            db,
            shipment_data()
        )

    assert error.value.status_code == 400


def test_prevent_double_cancellation(db):

    shipment = LogisticService.create_shipment(
        db,
        shipment_data()
    )

    LogisticService.update_status(
        db,
        shipment.id,
        "CANCELLED"
    )

    with pytest.raises(HTTPException):

        LogisticService.update_status(
            db,
            shipment.id,
            "CANCELLED"
        )

    assert db.get(ProductModel, 1).quantity == 100
