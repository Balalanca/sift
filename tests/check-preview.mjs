import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium } from "playwright";

const browser = await chromium.launch({ channel: "chromium", headless: true });
try {
	const page = await browser.newPage({ viewport: { width: 400, height: 600 } });
	page.setDefaultTimeout(5000);
	const issues = [];
	page.on("pageerror", (e) => issues.push(e.message));
	await page.route("**/*", (route) => {
		issues.push("network");
		return route.abort();
	});
	await page.setContent(await readFile("artifacts/sift-preview.html", "utf8"));
	await page.locator(".map circle").first().waitFor();
	await page.getByText("Discover", { exact: true }).click();
	await page.locator("article").first().waitFor();
	await page.getByText("Save", { exact: true }).first().click();
	await page.getByText("Remove", { exact: true }).waitFor();
	await page.getByText("Watchlist", { exact: true }).click();
	assert.equal(await page.locator("article").count(), 1);
	await page.getByText("Atlas", { exact: true }).click();
	await page.locator(".map circle").first().press("Enter");
	await page.locator(".trend span, .series rect").first().waitFor();
	await page.getByText("See picks", { exact: true }).click();
	await page.locator(".interest-tools article").first().waitFor();
	await page.getByText("Close picks", { exact: true }).click();
	await page.getByLabel("Adjust interest").selectOption("less");
	await page.getByLabel("Restore interest").waitFor();
	await page.getByText("Discover", { exact: true }).click();
	await page.locator(".source-toggle").click();
	await page.locator(".youtube summary").click();
	await page.getByText("Get ideas offline").click();
	await page.getByText("Random topic · Porcelain").click();
	assert.equal(
		await page.locator(".youtube input[type=text]").inputValue(),
		"Porcelain",
	);
	await page.getByText("Settings", { exact: true }).click();
	assert.equal(await page.locator("input[type=file]:enabled").count(), 0);
	assert.deepEqual(issues, []);
	console.log("Offline preview passed without network requests");
} finally {
	await browser.close();
}
