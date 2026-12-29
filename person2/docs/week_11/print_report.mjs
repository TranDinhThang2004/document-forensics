import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { withBrowserSession } from "../../frontend/tools/browser-session.mjs";

const frontend = fileURLToPath(new URL("../../frontend", import.meta.url));
const here = fileURLToPath(new URL(".", import.meta.url));
await withBrowserSession(frontend, async (browser) => {
  const page = await browser.newPage();
  await page.goto(pathToFileURL(join(here, "REPORT_AI_DATA.html")).href);
  await page.locator("figure img").last().evaluate((img) => img.decode());
  await page.pdf({
    path: join(here, "REPORT_AI_DATA.pdf"),
    format: "A4",
    printBackground: true,
    margin: { top: "16mm", bottom: "16mm", left: "17mm", right: "17mm" },
  });
});
