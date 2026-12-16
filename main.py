from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Product Catalogue API",
    description="API to fetch and search product catalogue data",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent
INPUT_FILE = BASE_DIR / "products.xlsx"

ALIASES = {
    "name": ["Product Name", "Product", "Name", "Title"],
    "sku": ["SKU ID", "SKU", "SKU Code"],
    "product_id": ["Product ID"],
    "price": ["Price", "Selling Price"],
    "mrp": ["MRP", "Original Price"],
    "discount": ["Discount %", "Discount", "Discount Percentage"],
    "category": ["Category"],
    "subcategory": ["Subcategory"],
    "department": ["Department"],
    "brand": ["Brand"],
    "color": ["Color", "Colour"],
    "fabric": ["Fabric", "Material"],
    "size": ["Size", "Sizes"],
    "availability": ["Availability", "Stock Status"],
    "image": ["Image URL", "Image", "Product Image"],
    "description": ["Description", "Product Description"],
    "url": ["Product URL", "URL", "Link"],
    "collection": ["Collection"],
}

PRODUCT_RESPONSE_FIELDS = (
    "name",
    "sku",
    "product_id",
    "price",
    "mrp",
    "discount",
    "category",
    "subcategory",
    "department",
    "brand",
    "color",
    "fabric",
    "size",
    "availability",
    "image",
    "description",
    "url",
)


def load_products() -> list[dict[str, str]]:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"{INPUT_FILE.name} not found in {BASE_DIR}")

    df = pd.read_excel(INPUT_FILE)
    df.columns = df.columns.str.strip()
    products = []

    for _, row in df.iterrows():
        product = {}
        for key, columns in ALIASES.items():
            value = ""
            for column in columns:
                if column in df.columns and pd.notna(row[column]):
                    value = str(row[column]).strip()
                    break
            product[key] = value

        if product["name"] or product["sku"]:
            products.append(product)

    return products


def product_response(product: dict[str, str]) -> dict[str, str]:
    return {field: product[field] for field in PRODUCT_RESPONSE_FIELDS}


def _parse_price(value: str) -> Optional[float]:
    normalized = value.replace("₹", "").replace(",", "").strip()
    if not normalized:
        return None

    try:
        return float(normalized)
    except ValueError:
        return None


products = load_products()


@app.get("/")
def home():
    return {
        "status": "success",
        "message": "Product Catalogue API is running",
        "total_products": len(products),
        "documentation": "/docs",
    }


@app.get("/api/products")
def get_products(
    search: Optional[str] = None,
    department: Optional[str] = None,
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    color: Optional[str] = None,
    fabric: Optional[str] = None,
    size: Optional[str] = None,
    collection: Optional[str] = None,
    limit: int = Query(default=8, ge=1, le=8),
    offset: int = Query(default=0, ge=0),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=422,
            detail="min_price must be less than or equal to max_price",
        )

    search_terms = search.casefold().split() if search else []
    result = []

    for product in products:
        searchable = " ".join(
            product[field]
            for field in (
                "name",
                "sku",
                "product_id",
                "category",
                "subcategory",
                "department",
                "brand",
                "color",
                "fabric",
                "size",
                "collection",
            )
        ).casefold()
        if search_terms and not all(term in searchable for term in search_terms):
            continue

        if (
            department
            and product["department"].casefold() != department.strip().casefold()
        ):
            continue

        if (
            category
            and category.strip().casefold() not in product["category"].casefold()
        ):
            continue

        if (
            subcategory
            and subcategory.strip().casefold() not in product["subcategory"].casefold()
        ):
            continue

        if color and color.strip().casefold() not in product["color"].casefold():
            continue

        if fabric and fabric.strip().casefold() not in product["fabric"].casefold():
            continue

        if size and size.strip().casefold() not in product["size"].casefold():
            continue

        if (
            collection
            and collection.strip().casefold() not in product["collection"].casefold()
        ):
            continue

        if min_price is not None or max_price is not None:
            price = _parse_price(product["price"])
            if price is None:
                continue
            if min_price is not None and price < min_price:
                continue
            if max_price is not None and price > max_price:
                continue

        result.append(product)

    total = len(result)
    page = [
        product_response(product)
        for product in result[offset : offset + limit]
    ]
    has_more = offset + len(page) < total
    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
        "next_offset": offset + limit if has_more else None,
        "data": page,
    }


@app.get("/api/products/sku/{sku}")
def get_product_by_sku(sku: str):
    normalized_sku = sku.casefold()
    for product in products:
        if product["sku"].casefold() == normalized_sku:
            return {"status": "success", "data": product_response(product)}

    raise HTTPException(status_code=404, detail="Product not found")


@app.get("/api/categories")
def get_categories():
    categories = sorted(
        {product["category"] for product in products if product["category"]}
    )
    return {"status": "success", "total": len(categories), "data": categories}


@app.get("/api/categories/{category}/products")
def get_category_products(category: str):
    normalized_category = category.casefold()
    result = [
        product_response(product)
        for product in products
        if product["category"].casefold() == normalized_category
    ]
    return {"status": "success", "total": len(result), "data": result}


@app.post("/api/reload")
def reload_products():
    global products
    products = load_products()
    return {
        "status": "success",
        "message": "Dataset reloaded successfully",
        "total_products": len(products),
    }
