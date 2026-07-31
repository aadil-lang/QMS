import logging
import uuid
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer

logger = logging.getLogger(__name__)

class CustomerService:
    @classmethod
    async def resolve_or_create_customer(
        cls,
        db: AsyncSession,
        name: str,
        email: str | None = None,
        phone: str | None = None,
        organization: str | None = None,
        address: str | None = None
    ) -> UUID:
        """
        Resolves an existing customer or creates a new one based on priority matching:
        1. Email Address (highest priority)
        2. Phone Number
        3. Customer Name + Organization
        
        If no match is found, creates a new customer.
        """
        # 1. Match by Email
        if email:
            stmt = select(Customer).where(func.lower(Customer.email) == email.lower())
            result = await db.execute(stmt)
            customers = result.scalars().all()
            if len(customers) == 1:
                return customers[0].id
            elif len(customers) > 1:
                logger.warning(f"Multiple customers found for email: {email}")
                return customers[0].id
                
        # 2. Match by Phone
        if phone:
            stmt = select(Customer).where(Customer.phone == phone)
            result = await db.execute(stmt)
            customers = result.scalars().all()
            if len(customers) == 1:
                return customers[0].id
            elif len(customers) > 1:
                logger.warning(f"Multiple customers found for phone: {phone}")
                return customers[0].id
                
        # 3. Match by Name + Organization
        if name and organization:
            stmt = select(Customer).where(
                and_(
                    func.lower(Customer.name) == name.lower(),
                    func.lower(Customer.organization) == organization.lower()
                )
            )
            result = await db.execute(stmt)
            customers = result.scalars().all()
            if len(customers) == 1:
                return customers[0].id
            elif len(customers) > 1:
                logger.warning(f"Multiple customers found for name+org: {name} - {organization}")
                return customers[0].id
                
        # If no match, create a new one
        new_customer = Customer(
            id=uuid.uuid4(),
            name=name or "Unknown Customer",
            email=email,
            phone=phone,
            organization=organization,
            address=address
        )
        db.add(new_customer)
        # Flush to DB so the new row exists and we can return its ID
        await db.flush()
        
        logger.info(f"Created new customer: {new_customer.id} - {new_customer.name}")
        return new_customer.id

customer_service = CustomerService()
