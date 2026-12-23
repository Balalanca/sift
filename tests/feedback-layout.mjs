import assert from "node:assert/strict";
import { mkdir, readFile } from "node:fs/promises";
import { chromium } from "playwright";

const browser = await chromium.launch({ channel: "chromium", headless: true });
try {
	const page = await browser.newPage({ viewport: { width: 520, height: 185 } });
	const sent = [];
	await page.exposeFunction("recordFixture", (message) => {
		sent.push(message.kind);
		return true;
	});
	await page.route("**/*", (route) =>
		route.fulfill({
			contentType: "text/html",
			body: `<!doctype html><style>body{margin:12px;font:14px Arial}h1{font-size:19px;margin:0}ytd-watch-metadata{display:block}#owner{margin-top:10px}</style>
 <ytd-watch-metadata><div id="title"><h1>How to throw a porcelain bowl</h1></div><div id="sift-feedback" data-id="abcdefghijk" data-sift-version="0.4.0">Old controls</div><div id="owner"><div id="channel-name"><a>Studio Notes</a></div></div></ytd-watch-metadata>`,
		}),
	);
	await page.goto("https://www.youtube.com/watch?v=abcdefghijk");
	await page.evaluate(() => {
		window.chrome.runtime = { sendMessage: window.recordFixture };
	});
	// Open only the isolated fixture's shadow tree for geometry and keyboard assertions.
	const source = await readFile("extension/dist/content.js", "utf8");
	await page.addScriptTag({
		content: source.replace('mode: "closed"', 'mode: "open"'),
	});
	const bar = page.locator("#sift-feedback .bar");
	await bar.waitFor({ timeout: 4000 });
	assert.equal(await page.locator("#sift-feedback").count(), 1);
	assert.equal(
		await page.locator("#sift-feedback").getAttribute("data-sift-version"),
		"0.9.6",
	);
	assert.equal(
		await bar
			.locator(".brand svg")
			.evaluate((el) => getComputedStyle(el).backgroundColor),
		"rgb(255, 0, 51)",
	);
	await mkdir("artifacts", { recursive: true });
	for (const dark of [false, true]) {
		await page.evaluate((dark) => {
			document.documentElement.toggleAttribute("dark", dark);
			document.body.style.background = dark ? "#0f0f0f" : "#fff";
			document.body.style.color = dark ? "#fafafa" : "#111";
			document.body.style.setProperty("--yt-spec-text-primary", "#00ff00");
			document.body.style.setProperty("--yt-spec-base-background", "#00ff00");
			document.body.style.setProperty(
				"--yt-spec-text-secondary",
				dark ? "#aaa" : "#555",
			);
		}, dark);
		assert.equal(
			await bar.evaluate((b) => getComputedStyle(b).backgroundColor),
			dark ? "rgb(39, 39, 39)" : "rgb(242, 242, 242)",
		);
		assert.equal(
			await bar
				.locator("button")
				.first()
				.evaluate((b) => getComputedStyle(b).color),
			dark ? "rgb(241, 241, 241)" : "rgb(15, 15, 15)",
		);
		for (const width of [490, 375, 350, 312, 290, 255, 230, 160]) {
			await page.locator("ytd-watch-metadata").evaluate((el, n) => {
				el.style.width = n + "px";
			}, width);
			assert.ok(
				await bar.evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
				`Overflow at ${width}`,
			);
			if (width === 490 || width === 312)
				await page.screenshot({
					path: `artifacts/rating-${dark ? "dark" : "light"}-${width}.png`,
				});
		}
	}
	assert.deepEqual(sent, []);
	await page.locator("ytd-watch-metadata").evaluate((el) => {
		el.style.width = "490px";
	});
	assert.equal(await bar.getByRole("button").count(), 2);
	assert.equal(await bar.locator("select").count(), 0);
	const yes = page.getByRole("button", { name: "For me", exact: true });
	await yes.click();
	await page.getByText("Saved in Sift").waitFor({ timeout: 3000 });
	assert.equal(await yes.getAttribute("aria-pressed"), "true");
	await page.waitForFunction(
		() =>
			getComputedStyle(
				document
					.querySelector("#sift-feedback")
					.shadowRoot.querySelector("button"),
			).backgroundColor === "rgb(207, 0, 41)",
	);
	await page.screenshot({
		path: "artifacts/rating-saved.png",
		animations: "disabled",
	});
	await page.keyboard.press("Tab");
	await page.keyboard.press("Enter");
	await page.waitForFunction(
		() =>
			document
				.querySelector("#sift-feedback")
				.shadowRoot.querySelectorAll("button")[1]
				.getAttribute("aria-pressed") === "true",
		null,
		{ timeout: 3000 },
	);
	assert.equal(await yes.getAttribute("aria-pressed"), "false");
	await page.keyboard.press("Enter");
	await page.getByText("Undone").waitFor({ timeout: 3000 });
	assert.deepEqual(sent, ["worth", "reject", "undo"]);
	assert.equal(await yes.getAttribute("aria-pressed"), "true");
	console.log(
		"Light and dark feedback controls fit at 8 widths. Rating, keyboard rejection and undo passed.",
	);
} finally {
	await browser.close();
}
