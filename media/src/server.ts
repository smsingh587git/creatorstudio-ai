import http from "node:http";

const port = Number(process.env.PORT ?? 3100);

const server = http.createServer((req, res) => {
  if (req.url === "/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        status: "ok",
        service: "creatorstudio-media",
        runtime: "remotion",
        compositions: ["StudioPlaceholder"],
      }),
    );
    return;
  }

  res.writeHead(404, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ error: "Not found" }));
});

server.listen(port, "0.0.0.0", () => {
  console.log(`CreatorStudio Media (Remotion) listening on port ${port}`);
});
