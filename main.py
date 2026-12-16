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
    "price": ["Price", "Selling Price"],
    "mrp": ["MRP", "Original Price"],
    "category": ["Category", "Subcategory"],
    "brand": ["Brand"],
    "image": ["Image URL", "Image", "Product Image"],
    "description": ["Description", "Product Description"],
    "color": ["Color", "Colour"],
    "fabric": ["Fabric", "Material"],
    "size": ["Size", "Sizes"],
    "url": ["Product URL", "URL", "Link"],
    "availability": ["Availability", "Stock Status"],
}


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
    category: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    result = products

    if category:
        normalized_category = category.casefold()
        result = [
            product
            for product in result
            if product["category"].casefold() == normalized_category
        ]

    if search:
        keyword = search.casefold()
        result = [
            product
            for product in result
            if any(
                keyword in product[field].casefold()
                for field in ("name", "sku", "category", "brand")
            )
        ]

    total = len(result)
    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": result[offset : offset + limit],
    }


@app.get("/api/products/sku/{sku}")
def get_product_by_sku(sku: str):
    normalized_sku = sku.casefold()
    for product in products:
        if product["sku"].casefold() == normalized_sku:
            return {"status": "success", "data": product}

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
        product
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
