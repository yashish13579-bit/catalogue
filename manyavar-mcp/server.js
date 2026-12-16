"use strict";

const { createApp } = require("./index.js");

const PORT = Number(process.env.PORT || 3000);
if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
  throw new Error("PORT must be an integer between 1 and 65535");
}

createApp().listen(PORT, "0.0.0.0", () => {
  console.log(`Manyavar MCP Server running on port ${PORT}`);
});
