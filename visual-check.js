const path = require("path");
const { chromium } = require("../node_modules/.pnpm/playwright@1.61.0/node_modules/playwright");

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  });

  const fileUrl = `file:///${path.resolve("index.html").replace(/\\/g, "/")}`;

  for (const [name, viewport] of [
    ["desktop", { width: 1440, height: 1100 }],
    ["mobile", { width: 390, height: 1200 }],
  ]) {
    const page = await browser.newPage({ viewport });
    await page.goto(fileUrl);
    await page.waitForSelector(".course-card");
    await page.screenshot({ path: `ui-${name}.png`, fullPage: true });
    await page.close();
  }

  await browser.close();
  console.log("ui-desktop.png");
  console.log("ui-mobile.png");
})();
