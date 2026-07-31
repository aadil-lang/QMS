import logging
import uuid
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product

logger = logging.getLogger(__name__)

class ProductService:
    @classmethod
    async def resolve_or_create_product(
        cls,
        db: AsyncSession,
        name: str
    ) -> UUID:
        """
        Resolves an existing product by name.
        If no match is found, creates a new product.
        """
        if not name:
            name = "Unknown Product"
            
        stmt = select(Product).where(func.lower(Product.name) == name.lower())
        result = await db.execute(stmt)
        products = result.scalars().all()
        
        if len(products) > 0:
            if len(products) > 1:
                logger.warning(f"Multiple products found for name: {name}")
            return products[0].id
                
        # If no match, create a new one
        new_product = Product(
            id=uuid.uuid4(),
            name=name
        )
        db.add(new_product)
        # Flush to DB so the new row exists and we can return its ID
        await db.flush()
        
        logger.info(f"Created new product: {new_product.id} - {new_product.name}")
        return new_product.id

product_service = ProductService()
