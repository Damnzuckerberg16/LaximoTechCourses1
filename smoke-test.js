const path = require("path");
const { chromium } = require("../node_modules/.pnpm/playwright@1.61.0/node_modules/playwright");

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  });
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
  const errors = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));

  const fileUrl = `file:///${path.resolve("index.html").replace(/\\/g, "/")}`;
  await page.goto(fileUrl);
  await page.evaluate(() => localStorage.removeItem("laximoWorkingDb"));
  await page.reload();
  await page.waitForSelector(".course-card");

  await page.click("#authButton");
  await page.click("[data-login-role='student']");
  await page.click("[data-tab='ml']");
  await page.click("[data-enroll='c-ml-1']");
  await page.click("[data-open-course='c-ml-1']");
  await page.click("#markLessonComplete");
  const progressText = await page.textContent("#resumePercent");
  await page.click("[data-close-modal]");

  await page.click("#authButton");
  await page.click("#authButton");
  await page.click("[data-login-role='admin']");
  await page.fill("[name='title']", "Prompt Engineering Basics");
  await page.selectOption("[name='subject']", "ai");
  await page.selectOption("[name='level']", "Beginner");
  await page.fill("[name='duration']", "10");
  await page.fill("[name='summary']", "Learn prompt structure, evaluation, and AI workflow design.");
  await page.click("#courseForm .primary-button");
  const courseCount = await page.textContent("#courseCount");
  const adminCourseVisible = await page.locator("text=Prompt Engineering Basics").count();

  await browser.close();

  const result = { fileUrl, errors, progressText, courseCount, adminCourseVisible };
  console.log(JSON.stringify(result, null, 2));
  if (errors.length) process.exit(1);
  if (!progressText || progressText === "0%") process.exit(1);
  if (!courseCount.includes("13")) process.exit(1);
  if (adminCourseVisible < 1) process.exit(1);
})();
