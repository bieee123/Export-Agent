from __future__ import annotations

from app.modules.products.api.schemas import (
    FactFieldResponse,
    ProductDetailResponse,
    ProductSummary,
)


def product_detail_response(product, fields) -> ProductDetailResponse:
    return ProductDetailResponse(
        product=ProductSummary.model_validate(product),
        fields=[FactFieldResponse(**row) for row in fields],
    )
