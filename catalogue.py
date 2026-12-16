
import pandas as pd
import json
import os
import webbrowser
from pathlib import Path

# ---------------------------------
# CONFIGURATION
# ---------------------------------

BASE_DIR = Path(__file__).parent
INPUT_FILE = BASE_DIR / "products.xlsx"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "index.html"

OUTPUT_DIR.mkdir(exist_ok=True)

# ---------------------------------
# READ DATASET
# ---------------------------------

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        "products.xlsx not found. Place your Excel file in this folder."
    )

df = pd.read_excel(INPUT_FILE)
df.columns = df.columns.str.strip()

# Map common dataset column names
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
    "availability": ["Availability", "Stock Status"]
}

def get_value(row, possible_names, default=""):
    for name in possible_names:
        if name in row.index and pd.notna(row[name]):
            return str(row[name]).strip()
    return default

# ---------------------------------
# PREPARE PRODUCTS
# ---------------------------------

products = []

for _, row in df.iterrows():

    product = {
        "name": get_value(row, ALIASES["name"], "Unnamed Product"),
        "sku": get_value(row, ALIASES["sku"], "N/A"),
        "price": get_value(row, ALIASES["price"]),
        "mrp": get_value(row, ALIASES["mrp"]),
        "category": get_value(row, ALIASES["category"], "Other"),
        "brand": get_value(row, ALIASES["brand"]),
        "image": get_value(row, ALIASES["image"]),
        "description": get_value(row, ALIASES["description"]),
        "color": get_value(row, ALIASES["color"]),
        "fabric": get_value(row, ALIASES["fabric"]),
        "size": get_value(row, ALIASES["size"]),
        "url": get_value(row, ALIASES["url"]),
        "availability": get_value(row, ALIASES["availability"])
    }

    products.append(product)

if not products:
    raise ValueError("No products found in the Excel dataset.")

# Convert to safe JSON for HTML
product_json = json.dumps(
    products, ensure_ascii=False
).replace("<", "\\u003c")

# ---------------------------------
# HTML CATALOGUE
# ---------------------------------

html = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>Product Catalogue</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f5f5f5;
    color: #222;
}

header {
    background: #171717;
    color: white;
    padding: 30px 6%;
}

header h1 {
    margin: 0;
    font-size: 30px;
}

header p {
    color: #ccc;
}

.container {
    padding: 30px 6%;
}

.filters {
    display: flex;
    gap: 12px;
    margin-bottom: 25px;
    flex-wrap: wrap;
}

input, select {
    padding: 13px;
    border: 1px solid #ddd;
    border-radius: 7px;
    font-size: 15px;
}

input {
    flex: 1;
    min-width: 200px;
}

select {
    min-width: 180px;
}

#count {
    margin-bottom: 20px;
    color: #666;
}

.grid {
    display: grid;
    grid-template-columns: repeat(
        auto-fill, minmax(230px, 1fr)
    );
    gap: 22px;
}

.card {
    background: white;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 2px 12px #00000010;
    transition: 0.2s;
}

.card:hover {
    transform: translateY(-4px);
}

.card img {
    width: 100%;
    height: 260px;
    object-fit: contain;
    background: #eee;
}

.details {
    padding: 16px;
}

.details h3 {
    margin: 0 0 10px;
    font-size: 17px;
}

.sku {
    color: #777;
    font-size: 12px;
}

.price {
    font-size: 18px;
    font-weight: bold;
    margin: 12px 0;
}

.category {
    color: #777;
    font-size: 13px;
}

button {
    background: #171717;
    color: white;
    border: none;
    padding: 11px 16px;
    border-radius: 5px;
    cursor: pointer;
    width: 100%;
}

button:hover {
    background: #444;
}

.no-results {
    padding: 40px;
    text-align: center;
    grid-column: 1 / -1;
}

.modal {
    display: none;
    position: fixed;
    inset: 0;
    background: #0009;
    z-index: 10;
    padding: 20px;
    overflow-y: auto;
}

.modal-content {
    background: white;
    max-width: 650px;
    margin: 40px auto;
    padding: 25px;
    border-radius: 10px;
}

.modal-content img {
    width: 100%;
    max-height: 350px;
    object-fit: contain;
}

.close {
    text-align: right;
    cursor: pointer;
    font-size: 25px;
}

@media(max-width: 600px) {
    .container {
        padding: 20px;
    }
}
</style>
</head>

<body>

<header>
    <h1>Product Catalogue</h1>
    <p>Explore our complete product collection</p>
</header>

<div class="container">

    <div class="filters">
        <input
            type="text"
            id="search"
            placeholder="Search product name or SKU..."
        >

        <select id="category">
            <option value="">All Categories</option>
        </select>
    </div>

    <div id="count"></div>

    <div class="grid" id="products"></div>

</div>

<div class="modal" id="modal">
    <div class="modal-content">
        <div class="close" onclick="closeModal()">×</div>
        <div id="modalBody"></div>
    </div>
</div>

<script>

const allProducts = __PRODUCTS__;

const grid = document.getElementById("products");
const search = document.getElementById("search");
const category = document.getElementById("category");

const categories = [
    ...new Set(
        allProducts.map(p => p.category).filter(Boolean)
    )
].sort();

categories.forEach(cat => {
    const option = document.createElement("option");
    option.value = cat;
    option.textContent = cat;
    category.appendChild(option);
});

function makeText(tag, value, className) {
    const el = document.createElement(tag);
    el.textContent = value || "";
    if (className) el.className = className;
    return el;
}

function renderProducts() {

    const keyword = search.value.toLowerCase();
    const selectedCategory = category.value;

    const filtered = allProducts.filter(p => {

        const matchesSearch =
            p.name.toLowerCase().includes(keyword) ||
            p.sku.toLowerCase().includes(keyword);

        const matchesCategory =
            !selectedCategory ||
            p.category === selectedCategory;

        return matchesSearch && matchesCategory;
    });

    grid.replaceChildren();

    document.getElementById("count").textContent =
        "Showing " + filtered.length +
        " of " + allProducts.length + " products";

    if (!filtered.length) {
        grid.appendChild(
            makeText("div", "No products found.", "no-results")
        );
        return;
    }

    filtered.forEach(p => {

        const card = document.createElement("div");
        card.className = "card";

        const img = document.createElement("img");
        img.src = /^https?:\/\//i.test(p.image)
            ? p.image : "";
        img.alt = p.name;
        img.loading = "lazy";
        img.onerror = () => {
            img.removeAttribute("src");
            img.alt = "Image unavailable";
        };

        const details = document.createElement("div");
        details.className = "details";

        details.appendChild(makeText("h3", p.name));
        details.appendChild(makeText("div", "SKU: " + p.sku, "sku"));
        details.appendChild(makeText("div", p.category, "category"));
        details.appendChild(makeText(
            "div",
            p.price ? "Price: ₹" + p.price : "Price not available",
            "price"
        ));

        const btn = makeText("button", "View Details");
        btn.onclick = () => showDetails(p);

        details.appendChild(btn);
        card.append(img, details);
        grid.appendChild(card);
    });
}

function showDetails(p) {

    const body = document.getElementById("modalBody");
    body.replaceChildren();

    const img = document.createElement("img");
    img.src = /^https?:\/\//i.test(p.image) ? p.image : "";
    img.alt = p.name;
    body.appendChild(img);

    body.appendChild(makeText("h2", p.name));

    const fields = [
        ["SKU", p.sku],
        ["Brand", p.brand],
        ["Category", p.category],
        ["Price", p.price ? "₹" + p.price : ""],
        ["MRP", p.mrp ? "₹" + p.mrp : ""],
        ["Colour", p.color],
        ["Fabric", p.fabric],
        ["Size", p.size],
        ["Availability", p.availability],
        ["Description", p.description]
    ];

    fields.forEach(([label, value]) => {
        if (value) {
            const pElement = document.createElement("p");
            pElement.appendChild(makeText("strong", label + ": "));
            pElement.appendChild(document.createTextNode(value));
            body.appendChild(pElement);
        }
    });

    if (/^https?:\/\//i.test(p.url)) {
        const link = document.createElement("a");
        link.href = p.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "View Product Online";
        body.appendChild(link);
    }

    document.getElementById("modal").style.display = "block";
}

function closeModal() {
    document.getElementById("modal").style.display = "none";
}

search.addEventListener("input", renderProducts);
category.addEventListener("change", renderProducts);

renderProducts();

</script>

</body>
</html>
"""

html = html.replace("__PRODUCTS__", product_json)

OUTPUT_FILE.write_text(html, encoding="utf-8")

print("--------------------------------")
print("PRODUCT CATALOGUE CREATED!")
print("--------------------------------")
print("Total Products:", len(products))
print("Catalogue:", OUTPUT_FILE)

webbrowser.open(OUTPUT_FILE.resolve().as_uri())
