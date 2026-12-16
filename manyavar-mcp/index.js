"use strict";

const express = require("express");
const { McpServer } = require("@modelcontextprotocol/sdk/server/mcp.js");
const { SSEServerTransport } = require("@modelcontextprotocol/sdk/server/sse.js");
const { z } = require("zod");

const DEFAULT_API_BASE = "https://catalogue-1-uzn7.onrender.com";
const PORT = Number(process.env.PORT || 3000);
const API_BASE = (process.env.CATALOGUE_API_BASE_URL || DEFAULT_API_BASE).replace(
  /\/+$/,
  "",
);
const transports = new Map();

function errorMessage(error) {
  return error instanceof Error ? error.message : String(error);
}

async function fetchCatalogueJson(url) {
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
    signal: AbortSignal.timeout(15000),
  });

  if (!response.ok) {
    throw new Error(`Catalogue API returned HTTP ${response.status}`);
  }

  return response.json();
}

function toolError(error) {
  return {
    isError: true,
    content: [{ type: "text", text: errorMessage(error) }],
  };
}

function createMcpServer(apiBase = API_BASE) {
  const server = new McpServer({
    name: "manyavar-product-tools",
    version: "1.0.0",
  });

  server.registerTool(
    "search_products",
    {
      description:
        "Search Manyavar, Mohey, and Kids products. Supports catalogue filters and returns up to 8 products per page.",
      inputSchema: {
        search: z.string().trim().min(1).optional(),
        department: z.string().trim().min(1).optional(),
        category: z.string().trim().min(1).optional(),
        subcategory: z.string().trim().min(1).optional(),
        min_price: z.number().nonnegative().optional(),
        max_price: z.number().nonnegative().optional(),
        color: z.string().trim().min(1).optional(),
        fabric: z.string().trim().min(1).optional(),
        size: z.string().trim().min(1).optional(),
        collection: z.string().trim().min(1).optional(),
        limit: z.number().int().min(1).max(8).optional().default(5),
        offset: z.number().int().nonnegative().optional().default(0),
      },
    },
    async (filters) => {
      try {
        const url = new URL(`${apiBase}/api/products`);
        for (const [key, value] of Object.entries(filters)) {
          if (value !== undefined) {
            url.searchParams.set(key, String(value));
          }
        }

        const result = await fetchCatalogueJson(url);
        return {
          content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
        };
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "get_product_details",
    {
      description: "Get product information using its exact SKU.",
      inputSchema: {
        sku: z.string().trim().min(1).describe("Exact product SKU"),
      },
    },
    async ({ sku }) => {
      try {
        const url = `${apiBase}/api/products/sku/${encodeURIComponent(sku)}`;
        const result = await fetchCatalogueJson(url);
        return {
          content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
        };
      } catch (error) {
        return toolError(error);
      }
    },
  );

  return server;
}

function createApp(apiBase = API_BASE) {
  const app = express();
  app.use(express.json({ limit: "1mb" }));

  app.get("/", (_req, res) => {
    res.json({
      status: "success",
      message: "Manyavar MCP Server is running",
    });
  });

  app.get("/sse", async (_req, res) => {
    const transport = new SSEServerTransport("/messages", res);
    const sessionId = transport.sessionId;
    transports.set(sessionId, transport);

    transport.onclose = () => {
      transports.delete(sessionId);
      console.log("MCP session closed:", sessionId);
    };

    try {
      await createMcpServer(apiBase).connect(transport);
      console.log("MCP connected:", sessionId);
    } catch (error) {
      transports.delete(sessionId);
      console.error("MCP connection error:", error);
      if (!res.headersSent) {
        res.status(500).send("MCP connection failed");
      }
    }
  });

  app.post("/messages", async (req, res) => {
    const sessionId = req.query.sessionId;
    const transport = transports.get(sessionId);

    if (!transport) {
      return res.status(404).json({ error: "MCP session not found" });
    }

    try {
      await transport.handlePostMessage(req, res, req.body);
    } catch (error) {
      console.error("MCP message error:", error);
      if (!res.headersSent) {
        res.status(500).send("Message handling failed");
      }
    }
  });

  return app;
}

if (require.main === module) {
  if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
    throw new Error("PORT must be an integer between 1 and 65535");
  }

  createApp().listen(PORT, "0.0.0.0", () => {
    console.log(`Manyavar MCP Server running on port ${PORT}`);
    console.log(`Catalogue API: ${API_BASE}`);
  });
}

module.exports = { createApp, createMcpServer };
