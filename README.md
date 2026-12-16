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

The workbook and generated catalogue are excluded from Git; provide your own `products.xlsx` locally.
