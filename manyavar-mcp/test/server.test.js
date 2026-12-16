"use strict";

const assert = require("node:assert/strict");
const http = require("node:http");
const { after, before, test } = require("node:test");
const { Client } = require("@modelcontextprotocol/sdk/client/index.js");
const { SSEClientTransport } = require("@modelcontextprotocol/sdk/client/sse.js");
const { createApp } = require("../index.js");

let apiServer;
let mcpServer;
let mcpApp;
let client;
let transport;
let apiUrl;
let mcpUrl;
const catalogueRequests = [];

function listen(server) {
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      server.removeListener("error", reject);
      resolve(server.address().port);
    });
  });
}

function close(server) {
  return new Promise((resolve, reject) => {
    server.close((error) => (error ? reject(error) : resolve()));
  });
}

before(async () => {
  apiServer = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    catalogueRequests.push(url);
    res.setHeader("Content-Type", "application/json");

    if (url.pathname === "/api/products") {
      res.end(
        JSON.stringify({
          status: "success",
          total: 1,
          limit: Number(url.searchParams.get("limit") || 8),
          offset: Number(url.searchParams.get("offset") || 0),
          has_more: false,
          next_offset: null,
          data: [{ name: "Test kurta", sku: "TEST-1" }],
        }),
      );
      return;
    }

    if (url.pathname === "/api/products/sku/TEST-1") {
      res.end(
        JSON.stringify({
          status: "success",
          data: { name: "Test kurta", sku: "TEST-1" },
        }),
      );
      return;
    }

    res.statusCode = 404;
    res.end(JSON.stringify({ detail: "Not found" }));
  });
  const apiPort = await listen(apiServer);
  apiUrl = `http://127.0.0.1:${apiPort}`;

  mcpApp = createApp(apiUrl);
  mcpServer = mcpApp.listen(0, "127.0.0.1");
  await new Promise((resolve, reject) => {
    mcpServer.once("error", reject);
    mcpServer.once("listening", resolve);
  });
  const mcpPort = mcpServer.address().port;
  mcpUrl = `http://127.0.0.1:${mcpPort}`;

  client = new Client(
    { name: "manyavar-mcp-test", version: "1.0.0" },
    { capabilities: {} },
  );
  transport = new SSEClientTransport(new URL(`${mcpUrl}/sse`));
  await client.connect(transport);
});

after(async () => {
  if (client) {
    await client.close();
  }
  if (mcpServer) {
    await close(mcpServer);
  }
  if (apiServer) {
    await close(apiServer);
  }
});

test("health endpoint reports server status", async () => {
  const response = await fetch(`${mcpUrl}/`);
  assert.equal(response.status, 200);
  assert.equal((await response.json()).status, "success");
});

test("MCP lists both catalogue tools", async () => {
  const result = await client.listTools();
  assert.deepEqual(
    result.tools.map((tool) => tool.name).sort(),
    ["get_product_details", "search_products"],
  );
});

test("search tool forwards catalogue filters and pagination", async () => {
  const result = await client.callTool({
    name: "search_products",
    arguments: {
      search: "kurta",
      department: "Men",
      max_price: 10000,
      limit: 8,
      offset: 8,
    },
  });

  assert.equal(result.isError, undefined);
  const body = JSON.parse(result.content[0].text);
  assert.equal(body.data[0].sku, "TEST-1");

  const request = catalogueRequests.find(
    (url) => url.pathname === "/api/products",
  );
  assert.equal(request.searchParams.get("search"), "kurta");
  assert.equal(request.searchParams.get("department"), "Men");
  assert.equal(request.searchParams.get("max_price"), "10000");
  assert.equal(request.searchParams.get("limit"), "8");
  assert.equal(request.searchParams.get("offset"), "8");
});

test("details tool looks up the exact SKU", async () => {
  const result = await client.callTool({
    name: "get_product_details",
    arguments: { sku: "TEST-1" },
  });

  assert.equal(result.isError, undefined);
  const body = JSON.parse(result.content[0].text);
  assert.equal(body.data.sku, "TEST-1");
  assert.ok(
    catalogueRequests.some(
      (url) => url.pathname === "/api/products/sku/TEST-1",
    ),
  );
});
