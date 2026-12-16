# Product Catalogue

This project builds a browser-based product catalogue from an Excel workbook and provides a FastAPI API for the same data.

## Setup

Place your `products.xlsx` workbook in the project directory, then install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Generate the HTML catalogue:

```powershell
python catalogue.py
```

The generated page is written to `output/index.html`.

Run the API:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Product search

`GET /api/products` supports `search`, `department`, `category`, `subcategory`,
`min_price`, `max_price`, `color`, `fabric`, `size`, `collection`, `limit`, and
`offset`. Supplied filters are combined with AND; text matching is
case-insensitive, and price bounds are inclusive. Category terms can match
compound dataset categories such as `Full Length Kurta Pajama`.

The page size defaults to 8 and cannot exceed 8. Use offsets `0`, `8`, `16`,
and so on to retrieve subsequent pages. `total` is the count before pagination;
`next_offset` is `null` when there are no more results.

Example:

```text
/api/products?search=kurta&department=Men&category=Kurta&max_price=10000&limit=8&offset=0
```

The current workbook has no populated `Collection` values, so collection
filters will return no matches until that column contains data.

## Manyavar MCP server

The separate Node.js MCP service is in `manyavar-mcp/`. It exposes
`search_products` and `get_product_details` over the legacy SSE transport.
The search tool forwards the catalogue filters and pagination options; the
maximum page size is 8.

```powershell
Set-Location manyavar-mcp
npm install
npm start
```

By default, the MCP service uses `https://catalogue-1-uzn7.onrender.com` for
the catalogue API and listens on port 3000. Set `CATALOGUE_API_BASE_URL` to use
a different API (for example `http://127.0.0.1:8000`) and `PORT` to change the
MCP server port. The health endpoint is `/`; the MCP SSE endpoint is `/sse`.
Run its integration tests with `npm test`.

The workbook and generated catalogue are excluded from Git; provide your own `products.xlsx` locally.
