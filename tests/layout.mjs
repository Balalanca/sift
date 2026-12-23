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
		ratings: {},
		metrics: { impressions: 22, distinct_picks: 20, creators: 19, batches: 2 },
		stats: { events: 50, videos: 38, creators: 16 },
		settings: { exploration: 70, shorts: false, languages: "", suppress: "" },
		feed: [
			{
				id: "abcdefghijk",
				creator: "Field Notes",
				story: "1345",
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
			["Chess", 40, ["Openings", "Endgames", "Blitz"]],
			["Jazz", 26, ["Blue Trio", "Night Quartet"]],
			["Pottery", 12, ["Glazing", "Throwing"]],
			["Astronomy", 4, []],
			...[
				"Guitar",
				"Animation",
				"Football",
				"History",
				"Weather",
				"Cooking",
				"Physics",
				"Aviation",
				"Metal",
				"Drawing",
				"Guitar lessons",
			].map((name, i) => [name, 3 + (i % 7), []]),
		].map(([label, strength, children], i) => ({
			label,
			strength,
			support: strength,
			videos: strength,
			days: Math.min(5, strength),
			featured: i < 3,
			state: "Established",
			links: [],
			months: {
				"2026-03": Math.floor(strength / 3),
				"2026-04": strength - Math.floor(strength / 3),
			},
			children: children.map((label, j) => ({
				label,
				strength: 5 - j,
				support: 5 - j,
				state: "Established",
				links: [],
				months: { "2026-03": 2, "2026-04": 3 - j },
			})),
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
	let localRefills = 0;
	let refills = 0;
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
		if (u.hostname === "127.0.0.1" && u.pathname === "/refresh") {
			localRefills++;
			if (localRefills > 1) {
				const k = localRefills % 3;
				state.feed = [
					{
						id: "rotate0000" + k,
						title: "Chess openings " + k,
						creator: "Example " + k,
						returning_pick: 1,
						reason: "Related to chess",
					},
				];
				return route.fulfill({ json: { added: 0, returning: 1 } });
			}
			return route.fulfill({ json: { added: 0 } });
		}
		if (u.hostname === "127.0.0.1" && u.pathname === "/discover") {
			assert.deepEqual(route.request().postDataJSON(), { personal: true });
			refills++;
			state.feed[1].latest = 0;
			state.feed[0].latest = 1;
			state.cooldown = 1;
			return route.fulfill({
				json: { added: 1, issues: ["YouTube metadata"] },
			});
		}
		if (u.hostname === "127.0.0.1" && u.pathname === "/settings") {
			Object.assign(state.settings, route.request().postDataJSON());
			return route.fulfill({ json: {} });
		}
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
					.locator(".family > circle")
					.evaluateAll((items) =>
						items.map((c) =>
							["cx", "cy", "r"].map((key) => Number(c.getAttribute(key))),
						),
					);
				assert.equal(circles.length, state.interests.length);
				assert.ok(
					Math.abs((circles[0][2] / circles[1][2]) ** 2 - 40 / 26) < 0.001,
				);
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
				const first = map.locator(".family > circle").first();
				await first.focus();
				await first.press("Enter");
				assert.equal(await first.getAttribute("aria-pressed"), "true");
				assert.equal(await map.locator(".satellite").count(), 3);
				await map.locator(".satellite circle").first().click();
				assert.equal(
					await page.getByLabel("Focus an interest").inputValue(),
					"0.0",
				);
				assert.equal(await map.locator("line").count(), 0);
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
				assert.equal(
					await map.locator(".family").count(),
					state.interests.length,
				);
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
	await page.getByLabel("Focus an interest").selectOption("3");
	assert.equal(
		await page.locator(".family > circle").first().getAttribute("aria-label"),
		"Astronomy",
	);
	assert.equal(await page.locator(".series rect").count(), 2);
	assert.ok(await page.getByText("RECORDED VIEWS").isVisible());
	await page.screenshot({ path: "artifacts/layout-Months.png" });
	await page.getByLabel("Reset interest map").click();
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
	state.interests[0].label = "Pottery";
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
	assert.equal(refills, 0);
	const local = page.getByRole("button", { name: "Refresh picks" });
	const refresh = page.getByRole("button", { name: "Find fresh picks" });
	await refresh.click();
	await page.getByText(/1 new pick at the top/).waitFor({ timeout: 3000 });
	assert.equal(refills, 1);
	assert.ok(await refresh.isDisabled());
	assert.ok(await local.isEnabled());
	assert.match(
		await page.locator("article").first().textContent(),
		/This video has many views/,
	);
	await page.getByText(/online refills left/).waitFor({ timeout: 3000 });
	assert.ok(await refresh.isEnabled());
	state.remaining = 0;
	state.cooldown = 0;
	state.feed[0].title = `Testing title overflow ${"VeryLongTitle".repeat(26)}`;
	state.feed[0].creator = "LongCreator".repeat(12);
	state.saved = [state.feed[0]];
	await page.setViewportSize({ width: 320, height: 600 });
	await page.reload();
	await local.click();
	await page.getByText(/Previous selection kept/).waitFor();
	assert.equal(localRefills, 1);
	assert.equal(await page.locator("article").count(), 2);
	assert.equal(refills, 1);
	for (const tab of ["Discover", "Watchlist", "Settings"]) {
		await page.locator("nav").getByText(tab).click();
		assert.ok(
			await page.evaluate(
				() => document.documentElement.scrollWidth <= innerWidth,
			),
			`long title overflow ${tab}`,
		);
	}
	await page.locator("nav").getByText("Atlas").click();
	await page.getByRole("button", { name: "Reload", exact: true }).click();
	await page
		.getByText("Map rebuilt from local history.")
		.waitFor({ timeout: 5000 });
	await page.locator("nav").getByText("Discover").click();
	for (let i = 2; i <= 13; i++) {
		await local.click();
		await page
			.locator("article")
			.filter({ hasText: "Chess openings " + (i % 3) })
			.waitFor({ timeout: 3000 });
		assert.match(await page.locator("article").textContent(), /Shown earlier/);
		assert.equal(refills, 1);
		assert.equal(localRefills, i);
	}
	await page.setViewportSize({ width: 1366, height: 850 });
	await page.goto("http://127.0.0.1:49321/popup.html?studio#Atlas");
	await page.getByLabel("Toggle map zoom").click();
	assert.equal(
		await page.getByLabel("Toggle map zoom").getAttribute("aria-pressed"),
		"true",
	);
	await page.getByLabel("Toggle map zoom").click();
	await page.getByLabel("Focus an interest").selectOption("0");
	await page.getByLabel("Custom Atlas label").fill("Handmade ceramics");
	await page.getByText("Rename", { exact: true }).click();
	await page.getByText("Atlas label updated locally.").waitFor();
	await page.reload();
	await page
		.getByLabel("Focus an interest")
		.selectOption({ label: "Handmade ceramics" });
	await page.getByText("Restore", { exact: true }).click();
	await page.getByText("Atlas label updated locally.").waitFor();
	await page.locator("nav").getByText("Discover").click();
	await page.locator("#intensity").press("End");
	await page.getByText(/15 unexplored/).waitFor();
	assert.equal(
		await page.evaluate(
			() => document.documentElement.scrollWidth <= innerWidth,
		),
		true,
	);
	await page.screenshot({ path: "artifacts/studio-test.png" });
	assert.deepEqual(errors, []);
	console.log(
		"Four views fit at 320, 360 and 400 px. All network requests intercepted.",
	);
} finally {
	await browser.close();
}
