import random
import uuid
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.domains.customer.schemas import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
)
from app.api.schemas.common.address import AddressRead
from app.db.models.country import Country
from app.db.models.customer import Customer
from app.db.models.province import Province

MIN_CUSTOMER_CODE = 1
MAX_CUSTOMER_CODE = 99999
MAX_CODE_COLLISION_RETRIES = 5


class DuplicateCustomerEmailError(Exception):
    """Raised when a customer email already exists."""


class InvalidAddressLocationError(Exception):
    """Raised when country_id or province_id is invalid or mismatched."""


class CustomerCodeExhaustedError(Exception):
    """Raised when no unique 4-digit customer_code is available."""


def _extract_country_code(country: Country | None) -> str | None:
    if not country:
        return None
    for attr in ("iso2_code", "code", "iso3_code"):
        val = getattr(country, attr, None)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _extract_province_code(province: Province | None) -> str | None:
    if not province:
        return None
    for attr in ("code", "abbreviation", "short_code"):
        val = getattr(province, attr, None)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _validate_location(
    db: Session,
    country_id: uuid.UUID,
    province_id: uuid.UUID,
) -> tuple[Country, Province]:
    country = db.get(Country, country_id)
    if not country:
        raise InvalidAddressLocationError("Country not found.")

    province = db.get(Province, province_id)
    if not province:
        raise InvalidAddressLocationError("Province not found.")

    province_country_id = getattr(province, "country_id", None)
    if province_country_id is not None and province_country_id != country.id:
        raise InvalidAddressLocationError(
            "Selected province does not belong to the specified country."
        )

    return country, province


def _generate_unique_customer_code(db: Session, max_attempts: int = 25) -> int:
    existing_codes = set(db.scalars(select(Customer.customer_code)).all())
    total_possible = MAX_CUSTOMER_CODE - MIN_CUSTOMER_CODE + 1
    if len(existing_codes) >= total_possible:
        raise CustomerCodeExhaustedError(
            f"All 4-digit customer codes ({MIN_CUSTOMER_CODE}-{MAX_CUSTOMER_CODE}) are in use."
        )

    for _ in range(max_attempts):
        code = random.randint(MIN_CUSTOMER_CODE, MAX_CUSTOMER_CODE)
        if code not in existing_codes:
            return code

    for code in range(MIN_CUSTOMER_CODE, MAX_CUSTOMER_CODE + 1):
        if code not in existing_codes:
            return code

    raise CustomerCodeExhaustedError(
        f"All 4-digit customer codes ({MIN_CUSTOMER_CODE}-{MAX_CUSTOMER_CODE}) are in use."
    )


def _to_customer_response(customer: Customer) -> CustomerResponse:
    address = AddressRead(
        address_line_1=customer.address_line_1,
        address_line_2=customer.address_line_2,
        city=customer.city,
        postal_code=customer.postal_code,
        country_id=customer.country_id,
        country_code=_extract_country_code(getattr(customer, "country", None)),
        province_id=customer.province_id,
        province_code=_extract_province_code(getattr(customer, "province", None)),
    )
    return CustomerResponse(
        id=customer.id,
        customer_code=customer.customer_code,
        first_name=customer.first_name,
        last_name=customer.last_name,
        email=customer.email,
        phone_number=customer.phone_number,
        address=address,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
    )


def _get_customer_with_location(
    db: Session, customer_id: uuid.UUID
) -> Customer | None:
    stmt = (
        select(Customer)
        .options(
            joinedload(Customer.country),
            joinedload(Customer.province),
        )
        .where(Customer.id == customer_id)
    )
    return db.scalars(stmt).first()


def create_customer(db: Session, payload: CustomerCreate) -> CustomerResponse:
    normalized_email = payload.email.strip().lower()

    existing = db.scalars(
        select(Customer).where(Customer.email == normalized_email)
    ).first()
    if existing:
        raise DuplicateCustomerEmailError("A customer with this email already exists.")

    country, province = _validate_location(
        db=db,
        country_id=payload.address.country_id,
        province_id=payload.address.province_id,
    )

    first_name = payload.first_name.strip()
    last_name = payload.last_name.strip()
    phone_number = payload.phone_number.strip() if payload.phone_number else None
    address_line_1 = payload.address.address_line_1.strip()
    address_line_2 = (
        payload.address.address_line_2.strip() if payload.address.address_line_2 else None
    )
    city = payload.address.city.strip()
    postal_code = payload.address.postal_code.strip().upper()

    for attempt in range(MAX_CODE_COLLISION_RETRIES):
        customer_code = _generate_unique_customer_code(db=db)
        customer = Customer(
            id=uuid.uuid4(),
            customer_code=customer_code,
            first_name=first_name,
            last_name=last_name,
            email=normalized_email,
            phone_number=phone_number,
            address_line_1=address_line_1,
            address_line_2=address_line_2,
            city=city,
            postal_code=postal_code,
            country_id=payload.address.country_id,
            province_id=payload.address.province_id,
        )
        customer.country = country
        customer.province = province

        db.add(customer)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            email_exists = db.scalars(
                select(Customer).where(Customer.email == normalized_email)
            ).first()
            if email_exists:
                raise DuplicateCustomerEmailError(
                    "A customer with this email already exists."
                ) from exc
            if attempt == MAX_CODE_COLLISION_RETRIES - 1:
                raise
            continue

        db.refresh(customer)
        customer.country = country
        customer.province = province
        return _to_customer_response(customer)

    raise CustomerCodeExhaustedError("Unable to assign a unique customer code.")


def get_customer_by_id(
    db: Session, customer_id: uuid.UUID
) -> CustomerResponse | None:
    customer = _get_customer_with_location(db=db, customer_id=customer_id)
    return _to_customer_response(customer) if customer else None


def list_customers(
    db: Session, skip: int = 0, limit: int = 50
) -> list[CustomerResponse]:
    stmt = (
        select(Customer)
        .options(
            joinedload(Customer.country),
            joinedload(Customer.province),
        )
        .order_by(Customer.created_at.desc(), Customer.id)
        .offset(skip)
        .limit(limit)
    )
    customers = db.scalars(stmt).unique().all()
    return [_to_customer_response(customer) for customer in customers]


def update_customer(
    db: Session,
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
) -> CustomerResponse | None:
    customer = _get_customer_with_location(db=db, customer_id=customer_id)
    if not customer:
        return None

    updates = payload.model_dump(exclude_unset=True, exclude={"address"})
    if "email" in updates and updates["email"] is not None:
        normalized_email = updates["email"].strip().lower()
        conflict = db.scalars(
            select(Customer).where(
                Customer.email == normalized_email,
                Customer.id != customer_id,
            )
        ).first()
        if conflict:
            raise DuplicateCustomerEmailError("A customer with this email already exists.")
        updates["email"] = normalized_email

    if "first_name" in updates and updates["first_name"] is not None:
        updates["first_name"] = updates["first_name"].strip()
    if "last_name" in updates and updates["last_name"] is not None:
        updates["last_name"] = updates["last_name"].strip()
    if "phone_number" in updates and updates["phone_number"] is not None:
        updates["phone_number"] = updates["phone_number"].strip()

    for field, value in updates.items():
        setattr(customer, field, value)

    if payload.address is not None:
        addr_updates = payload.address.model_dump(exclude_unset=True)
        target_country_id = addr_updates.get("country_id", customer.country_id)
        target_province_id = addr_updates.get("province_id", customer.province_id)

        country, province = _validate_location(
            db=db,
            country_id=target_country_id,
            province_id=target_province_id,
        )

        for field, value in addr_updates.items():
            if value is None and field in {
                "address_line_1",
                "city",
                "postal_code",
                "country_id",
                "province_id",
            }:
                continue
            if field == "postal_code" and isinstance(value, str):
                value = value.strip().upper()
            elif isinstance(value, str):
                value = value.strip()
            setattr(customer, field, value)

        customer.country = country
        customer.province = province

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateCustomerEmailError(
            "A customer with this email already exists."
        ) from exc

    db.refresh(customer)
    refreshed = _get_customer_with_location(db=db, customer_id=customer.id) or customer
    return _to_customer_response(refreshed)