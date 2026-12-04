import fs from "node:fs/promises";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";

const port = Number(process.env.PORT ?? 3100);
const entryPoint = path.resolve(process.cwd(), "src", "index.ts");

let bundlePromise: Promise<string> | null = null;

async function getServeUrl(): Promise<string> {
  if (!bundlePromise) {
    bundlePromise = bundle({
      entryPoint,
      onProgress: () => {},
    });
  }
  return bundlePromise;
}

async function readJsonBody(req: http.IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  for await (const chunk of req) {
    chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf-8"));
}

const server = http.createServer(async (req, res) => {
  if (req.url === "/health" && req.method === "GET") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        status: "ok",
        service: "creatorstudio-media",
        runtime: "remotion",
        compositions: ["StudioPlaceholder", "StoryboardComposition"],
      }),
    );
    return;
  }

  if (req.url === "/render" && req.method === "POST") {
    let tempOut: string | null = null;
    try {
      const payload = (await readJsonBody(req)) as {
        compositionId?: string;
        inputProps?: Record<string, unknown>;
      };
      const compositionId = payload.compositionId || "StoryboardComposition";
      const inputProps = payload.inputProps || {};

      const serveUrl = await getServeUrl();
      const browserExecutable =
        process.env.PUPPETEER_EXECUTABLE_PATH || undefined;

      const composition = await selectComposition({
        serveUrl,
        id: compositionId,
        inputProps,
        browserExecutable,
        chromiumOptions: {
          enableMultiProcessOnLinux: true,
        },
      });

      tempOut = path.join(
        os.tmpdir(),
        `creatorstudio-render-${Date.now()}-${Math.random().toString(36).slice(2)}.mp4`,
      );

      await renderMedia({
        composition,
        serveUrl,
        codec: "h264",
        outputLocation: tempOut,
        inputProps,
        browserExecutable,
        chromiumOptions: {
          enableMultiProcessOnLinux: true,
        },
      });

      const videoBytes = await fs.readFile(tempOut);
      res.writeHead(200, {
        "Content-Type": "video/mp4",
        "Content-Length": String(videoBytes.length),
      });
      res.end(videoBytes);
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      res.writeHead(500, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: message }));
    } finally {
      if (tempOut) {
        await fs.unlink(tempOut).catch(() => {});
      }
    }
    return;
  }

  res.writeHead(404, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ error: "Not found" }));
});

server.listen(port, "0.0.0.0", () => {
  console.log(`CreatorStudio Media (Remotion) listening on port ${port}`);
});
