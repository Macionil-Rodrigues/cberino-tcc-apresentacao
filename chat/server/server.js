import { createAppServer } from "./app.js";

const port = Number.parseInt(process.env.PORT || "3000", 10);
const host = process.env.HOST || "0.0.0.0";
const server = createAppServer();

server.listen(port, host, () => {
  console.log(JSON.stringify({
    timestamp: new Date().toISOString(),
    event: "server_started",
    host,
    port,
    mode: (process.env.CHAT_MODE || "unavailable").toLowerCase(),
  }));
});

function shutdown(signal) {
  console.log(JSON.stringify({
    timestamp: new Date().toISOString(),
    event: "server_stopping",
    signal,
  }));

  server.close((error) => {
    process.exit(error ? 1 : 0);
  });
}

process.on("SIGINT", () => shutdown("SIGINT"));
process.on("SIGTERM", () => shutdown("SIGTERM"));
