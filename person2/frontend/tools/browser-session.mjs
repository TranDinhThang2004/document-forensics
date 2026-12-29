import { existsSync } from "node:fs";
import { mkdtemp, realpath, rm } from "node:fs/promises";
import { dirname, join } from "node:path";
import { chromium } from "playwright-core";
import { build, preview } from "vite";

function browserPath() {
  const edge = [process.env["ProgramFiles(x86)"], process.env.ProgramFiles]
    .filter(Boolean)
    .map((directory) => join(directory, "Microsoft", "Edge", "Application", "msedge.exe"));
  const result = process.env.BROWSER_EXECUTABLE || edge.find(existsSync);
  if (!result) {
    throw new Error("Set BROWSER_EXECUTABLE to a local Edge or Chromium binary");
  }
  return result;
}

export async function withBrowserSession(root, action, { renderer = false } = {}) {
  const parent = await realpath(join(root, "node_modules"));
  const outDir = await mkdtemp(join(parent, ".week05-"));
  try {
    const config = {
      root,
      clearScreen: false,
      logLevel: "error",
      publicDir: renderer ? false : "public",
      build: {
        outDir,
        rollupOptions: renderer ? { input: join(root, "tools", "renderer.html") } : {},
      },
    };
    await build(config);
    const server = await preview({ ...config, preview: { host: "127.0.0.1", port: 0 } });
    let browser;
    try {
      browser = await chromium.launch({ executablePath: browserPath(), headless: true });
      const address = server.httpServer.address();
      return await action(browser, `http://127.0.0.1:${address.port}/`);
    } finally {
      try {
        await browser?.close();
      } finally {
        await new Promise((resolve, reject) => server.httpServer.close((error) => error ? reject(error) : resolve()));
      }
    }
  } finally {
    const resolved = await realpath(outDir);
    if (dirname(resolved) === parent) await rm(resolved, { recursive: true });
  }
}
