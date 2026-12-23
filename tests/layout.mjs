// Offline MV3 layout checks. All requests are intercepted in a temporary browser.
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const browser = await chromium.launch({ channel: "chromium", headless: true });
try {
	const page = await browser.newPage({ viewport: { width: 400, height: 600 } });
	const errors = [];
	page.on("pageerror", (error) => errors.push(error.message));
	const state = {
		stats: { events: 50, videos: 38, creators: 16 },
		settings: { exploration: 70, shorts: false, languages: "", suppress: "" },
		feed: [
			{
				id: "abcdefghijk",
				creator: "Field Notes",
				title: "A field guide to the architecture of old railway stations",
				reason: "Adjacent to urban design • New creator",
				seconds: 832,
			},
			{
				id: "12345678901",
				creator: "Clay Works",
				title: "Throwing a narrow-necked vase",
				reason: "Explore a new subject • New creator",
			},
		],
		interests: [
			"Design",
			"Cities",
			"Gardens",
			"Ceramics",
			"Clay",
			"Glazes",
			"Guitar",
			"Jazz",
			"Reefs",
			"Tides",
			"Plankton",
			"History",
		].map((label, i) => ({
			label,
			strength: 1 + (i % 5),
			support: i + 1,
			state: i % 4 ? "Established" : "Dormant",
			community: Math.floor(i / 3),
			links: i % 3 === 0 ? [i + 1, i + 2] : [],
			months: { "2026-03": 2, "2026-04": 4 },
		})),
		languages: { en: 50 },
		saved: [],
		blocks: [],
		remaining: 8,
		gateway: true,
		catalogue: 15,
		total: 38,
		sample: 38,
	};
	await page.route("**/*", (route) => {
		const u = new URL(route.request().url());
		if (
			u.origin === "http://127.0.0.1:49321" &&
			["/popup.html", "/popup.css", "/popup.js", "/youtube.png"].includes(
				u.pathname,
			)
		)
			return route.fulfill({ path: `extension/dist${u.pathname}` });
		if (u.hostname === "127.0.0.1" && u.pathname === "/session")
			return route.fulfill({ json: { token: "fixture" } });
		if (u.hostname === "127.0.0.1" && u.pathname === "/rebuild")
			return route.fulfill({ json: {} });
		if (u.hostname === "127.0.0.1" && u.pathname === "/state")
			return route.fulfill({ json: state });
		return route.abort();
	});
	await mkdir("artifacts", { recursive: true });
	await page.goto("http://127.0.0.1:49321/popup.html");
	await page.locator("article").first().waitFor({ timeout: 5000 });
	for (const width of [400, 360, 320]) {
		await page.setViewportSize({ width, height: 600 });
		for (const name of ["Discover", "Watchlist", "Settings", "Atlas"]) {
			await page.locator("nav").getByText(name, { exact: true }).click();
			if (name === "Atlas") {
				const map = page.locator(".map");
				const circles = await map
					.locator("circle")
					.evaluateAll((items) =>
						items.map((c) =>
							["cx", "cy", "r"].map((key) => Number(c.getAttribute(key))),
						),
					);
				assert.equal(circles.length, state.interests.length);
				const stops = await map
					.locator("radialGradient stop")
					.evaluateAll((items) =>
						items.map((s) => Number(s.getAttribute("stop-opacity"))),
					);
				assert.ok(
					stops.length > 0 &&
						stops.every((v) => v >= 0 && v < 1) &&
						stops.some((v) => v > 0.8),
				);
				const first = map.locator("circle").first();
				await first.click();
				assert.equal(await first.getAttribute("aria-pressed"), "true");
				assert.ok(await map.locator("line.lit").count());
				if (width === 400)
					await page.screenshot({ path: "artifacts/layout-Focus.png" });
				await page.getByLabel("Reset interest map").click();
				await page.mouse.move(1, 1);
				assert.equal(await map.locator(".muted").count(), 0);
				for (const [i, [x, y, r]] of circles.entries())
					for (const [a, b, size] of circles.slice(0, i))
						assert.ok(
							Math.hypot(x - a, y - b) >= r + size,
							"overlapping interests",
						);
				const initial = await map.getAttribute("viewBox");
				await page.getByLabel("Zoom in", { exact: true }).click();
				assert.notEqual(await map.getAttribute("viewBox"), initial);
				await page.getByLabel("Reset interest map").click();
				assert.equal(await map.getAttribute("viewBox"), initial);
			}
			if (width === 400)
				await page.screenshot({ path: `artifacts/layout-${name}.png` });
			assert.ok(
				await page.evaluate(
					() => document.documentElement.scrollWidth <= innerWidth,
				),
				`${name} at ${width}`,
			);
		}
	}
	state.interests = Array.from({ length: 128 }, (_, i) => ({
		...state.interests[i % 12],
		label: `Topic ${i}`,
		strength: 128 - i,
		links: [(i + 1) % 128],
		state: "Established",
	}));
	await page.reload();
	await page.locator("nav").getByText("Atlas").click();
	const cells = page.locator(".map circle");
	await cells.first().waitFor({ timeout: 5000 });
	assert.equal(await cells.count(), 12);
	await page.getByRole("button", { name: "Next", exact: true }).click();
	assert.equal(await cells.first().getAttribute("aria-label"), "Topic 12");
	await page.getByLabel("Focus an interest").selectOption("jump-127");
	assert.equal(await cells.count(), 8);
	assert.equal(
		await page
			.locator('.map circle[aria-pressed="true"]')
			.getAttribute("aria-label"),
		"Topic 127",
	);
	await page.getByRole("button", { name: "Previous", exact: true }).click();
	assert.equal(await cells.count(), 12);
	await page.setViewportSize({ width: 1280, height: 800 });
	await page.screenshot({ path: "artifacts/layout-Wide.png" });
	state.feed = [
		{
			...state.feed[0],
			source: "community",
			title: "This video has many views",
			reason: "Connects maps and pottery • New creator",
		},
		{
			...state.feed[1],
			source: "community",
			title: "Making pottery",
			reason: "Connects clay and jazz • New creator",
		},
	];
	state.interests[0].label = "pottery · clay";
	state.interests[0].support = 10;
	await page.reload();
	await page.locator("article").first().waitFor();
	assert.match(
		await page.locator("article").first().textContent(),
		/Matches your interests in pottery/,
	);
	assert.doesNotMatch(
		await page.locator("article").last().textContent(),
		/pottery|maps/,
	);
	await page.locator("nav").getByText("Atlas").click();
	await page.getByRole("button", { name: "Reload", exact: true }).click();
	await page
		.getByText("Map rebuilt from local history.")
		.waitFor({ timeout: 5000 });
	assert.deepEqual(errors, []);
	console.log(
		"Four views fit at 320, 360 and 400 px. All network requests intercepted.",
	);
} finally {
	await browser.close();
}
