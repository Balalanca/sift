import assert from "node:assert/strict";
import { chromium } from "playwright";

const browser = await chromium.launch({ channel: "chromium", headless: true });
try {
	const p = await browser.newPage({ viewport: { width: 320, height: 600 } });
	p.setDefaultTimeout(10000);
	let n = 1;
	const errors = [];
	p.on("pageerror", (e) => errors.push(e.message));
	let refills = 0;
	await p.route("**/*", (route) => {
		const u = new URL(route.request().url());
		if (u.hostname !== "127.0.0.1") return route.abort();
		if (["/popup.html", "/popup.css", "/popup.js"].includes(u.pathname))
			return route.fulfill({ path: `extension/dist${u.pathname}` });
		if (u.pathname === "/session")
			return route.fulfill({ json: { token: "fixture" } });
		if (u.pathname === "/discover") {
			refills++;
			return route.fulfill({
				status: 429,
				json: { detail: "Wait before retrying." },
			});
		}
		if (u.pathname === "/state")
			return route.fulfill({
				json: {
					interests: Array.from({ length: n }, (_, i) => ({
						label: `Sample ${i}`,
						support: i ? 3 + ((i * 5) % 24) : 110,
						children: Array.from({ length: (i * 3) % 11 }, (_, j) => ({
							label: `Cell ${j}`,
							support: 2 + j,
						})),
					})),
					stats: { events: 1700 },
					settings: { exploration: 42, thumbnails: false },
					sample: 500,
					remaining: 1,
					saved: [],
					blocks: [],
					feed: [
						{ creator: "Sift", title: "A long test title", id: "abcdefghijk" },
					],
				},
			});
		return route.abort();
	});
	for (n of [1, 3, 7, 15, 28, 44, 55]) {
		await p.goto("http://127.0.0.1:49321/popup.html");
		await p.getByText("Refresh picks", { exact: true }).waitFor();
		assert.equal(
			await p
				.getByText("1 online refill left today (UTC)", { exact: true })
				.count(),
			1,
		);
		const start = performance.now();
		await p.getByRole("button", { name: "Atlas", exact: true }).click();
		const stats = await p.evaluate(() => {
			const roots = [...document.querySelectorAll(".family>circle")];
			const xyz = (c) =>
				["cx", "cy", "r"].map((k) => Number(c.getAttribute(k)));
			let collision = 0,
				outside = 0;
			for (const [i, c] of roots.entries()) {
				const [x, y, r] = xyz(c);
				for (const other of roots.slice(0, i)) {
					const [a, b, s] = xyz(other);
					if (Math.hypot(a - x, b - y) < s + r - 0.01) collision++;
				}
				for (const child of c.parentElement.querySelectorAll(
					".satellite circle",
				)) {
					const [a, b, s] = xyz(child);
					if (Math.hypot(a - x, b - y) + s > r + 0.001) outside++;
				}
			}
			return [
				roots.length,
				collision,
				outside,
				document.documentElement.scrollWidth,
			];
		});
		console.log(
			n,
			"subjects",
			stats,
			Math.round(performance.now() - start),
			"ms including click",
		);
		assert.deepEqual(stats, [n, 0, 0, 320]);
		await p.locator(".family>circle").last().press("Enter");
		await p.locator(".family>circle").first().press("Home");
		assert.equal(await p.locator(".family").count(), n);
	}
	await p.getByRole("button", { name: "Discover", exact: true }).click();
	await p.getByRole("button", { name: "Search", exact: true }).click();
	await p.getByRole("button", { name: "Find fresh picks" }).click();
	await p.getByText(/Wait before retrying/).waitFor();
	assert.equal(refills, 1);
	assert.equal(await p.locator("article").count(), 1);
	assert.ok(await p.getByText("Refresh picks").isEnabled());
	assert.deepEqual(errors, []);
	console.log("Cooldown recovery passed");
} finally {
	await browser.close();
}
