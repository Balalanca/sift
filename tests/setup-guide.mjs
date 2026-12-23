import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const setup = await readFile("packaging/windows/Setup.html", "utf8");
await mkdir("artifacts", { recursive: true });
const root = await mkdtemp(resolve("artifacts", "Sift # céramique 100% "));
const html = join(root, "Setup.html");
await writeFile(html, setup);
const browser = await chromium.launch({
	channel: process.env.SIFT_BROWSER || "chromium",
	headless: true,
});
try {
	const page = await browser.newPage();
	const errors = [];
	page.on("pageerror", (error) => errors.push(error.message));
	page.on("request", (r) => {
		if (r.url() !== pathToFileURL(html).href) errors.push(r.url());
	});
	await page.route(/^https?:/, (r) => r.abort());
	await page.addInitScript(() =>
		Object.defineProperty(navigator, "clipboard", {
			value: {
				writeText: async (text) => {
					window.copied = text;
				},
			},
		}),
	);
	await page.goto(pathToFileURL(html).href);
	const field = page.getByLabel("Sift extension folder");
	const expected =
		process.platform === "win32"
			? join(root, "extension")
			: "%LOCALAPPDATA%\\Programs\\Sift\\extension";
	assert.equal(await field.inputValue(), expected);
	assert.equal(await page.evaluate(() => window.copied), undefined);
	await page.getByRole("button", { name: "Copy path" }).click();
	assert.equal(await page.evaluate(() => window.copied), expected);
	await page.evaluate(() => {
		navigator.clipboard.writeText = async () => {
			throw Error("denied");
		};
	});
	await page.getByText("Copy path", { exact: true }).click();
	await page.getByText(/Press Ctrl \+ C/).waitFor();
	assert.equal(
		await field.evaluate((e) =>
			e.value.substring(e.selectionStart, e.selectionEnd),
		),
		expected,
	);
	await page.reload();
	for (const width of [320, 768, 1280]) {
		await page.setViewportSize({ width, height: 800 });
		assert.ok(
			await page.evaluate(
				() => document.documentElement.scrollWidth <= innerWidth,
			),
		);
		if (width === 768)
			await page.screenshot({
				path: "artifacts/guide-test.png",
				fullPage: true,
			});
	}
	assert.deepEqual(errors, []);
	console.log(
		"Offline guide passed: Unicode paths, copy, manual fallback and three widths",
	);
} finally {
	await browser.close();
}
