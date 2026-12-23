// Opt-in live layout check. Only a public NASA link in a fresh signed-out profile.
// No media playback, consent bypass, feedback submission or profile access.

import { resolve } from "node:path";
import { chromium } from "playwright";

const ext = resolve("extension/dist");
const browser = await chromium.launchPersistentContext("", {
	channel: "chromium",
	headless: true,
	args: [
		`--disable-extensions-except=${ext}`,
		`--load-extension=${ext}`,
		"--autoplay-policy=user-gesture-required",
	],
});
try {
	const page = await browser.newPage();
	await page.route("**/*", (route) => {
		const req = route.request();
		if (
			req.resourceType() === "media" ||
			new URL(req.url()).hostname.endsWith("googlevideo.com")
		)
			return route.abort();
		return route.continue();
	});
	const response = await page.goto(
		"https://www.youtube.com/watch?v=GUqsH5y1j1M",
		{ waitUntil: "domcontentloaded", timeout: 35000 },
	);
	console.log("Public video", response?.status(), new URL(page.url()).hostname);
	if (!response?.ok() || new URL(page.url()).hostname !== "www.youtube.com")
		throw Error("Video page unavailable");
	await page
		.locator("ytd-watch-metadata #title h1")
		.first()
		.waitFor({ timeout: 18000 });
	await page
		.locator("#sift-feedback")
		.waitFor({ timeout: 18000 })
		.catch(async (e) => {
			console.log(
				"Mounted",
				await page.locator("#sift-feedback").count(),
				"header",
				await page.locator("ytd-watch-metadata #title").count(),
			);
			throw e;
		});
	const count = await page.locator("#sift-feedback").count();
	const creator = await page
		.locator("ytd-watch-metadata #owner #channel-name a")
		.first()
		.isVisible();
	console.log({ count, creator });
	if (!creator || count !== 1) throw Error("Unexpected YouTube layout");
} finally {
	await browser.close();
}
