import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { chromium } from "playwright";

const root = await mkdtemp(join(tmpdir(), "sift-test-"));
const bundled = process.env.SIFT_BUNDLE;
const ext = resolve(bundled ? join(bundled, "extension") : "extension/dist");
const health = async () =>
	fetch("http://127.0.0.1:49321/health", {
		signal: AbortSignal.timeout(1000),
	}).then(
		(r) => r.ok,
		() => false,
	);
if (await health())
	throw Error("Stop the existing engine before the smoke test");
function startEngine(restart = false) {
	return spawn(
		bundled
			? resolve(bundled, "Sift.exe")
			: process.env.PYTHON || resolve(".venv/Scripts/python.exe"),
		bundled
			? restart
				? ["--auto"]
				: process.env.SIFT_TEST_LAUNCHER
					? []
					: ["--smoke"]
			: ["-m", "sift"],
		{
			cwd: "backend",
			env: { ...process.env, LOCALAPPDATA: root },
			windowsHide: true,
		},
	);
}
let engine = startEngine();
async function stopFixture() {
	if (engine.exitCode === null && engine.signalCode === null) {
		const done = once(engine, "exit");
		engine.kill();
		await done;
	}
}
async function waitReady() {
	engine.stderr.on("data", (data) =>
		console.error(data.toString().slice(-800)),
	);
	const deadline = Date.now() + 30000;
	while (!(await health())) {
		if (engine.exitCode !== null || Date.now() > deadline)
			throw Error("Isolated test engine failed");
		await new Promise((resolve) => setTimeout(resolve, 300));
	}
}
let context;
try {
	await waitReady();
	const manifest = JSON.parse(
		await readFile(join(ext, "manifest.json"), "utf8"),
	);
	const running = await (await fetch("http://127.0.0.1:49321/health")).json();
	assert.equal(
		running.version,
		manifest.version,
		"extension and engine versions must match",
	);
	context = await chromium.launchPersistentContext("", {
		channel: process.env.SIFT_BROWSER || "chromium",
		executablePath: process.env.SIFT_TEST_BROWSER_PATH,
		headless: true,
		args: [`--disable-extensions-except=${ext}`, `--load-extension=${ext}`],
		viewport: { width: 400, height: 600 },
	});
	const page = await context.newPage();
	page.on("pageerror", (err) => console.error(err.message));
	page.on("response", (r) => {
		if (r.url().includes("127.0.0.1")) console.log(r.status(), r.url());
	});
	await page.route("https://**/*", (route) => route.abort());
	await page.goto(
		"chrome-extension://aclfadmiahemgelnmdbjdpbipdnceiap/popup.html",
	);
	await mkdir("artifacts", { recursive: true });
	await page.locator("input[type=file]").waitFor({ timeout: 8000 });
	await page.screenshot({ path: "artifacts/welcome.png" });
	await page
		.locator("input[type=file]")
		.setInputFiles("fixtures/synthetic/views.json");
	const cards = page.locator("article a");
	const examples = page.getByText(/^Starter collection ·/);
	await examples.waitFor({ timeout: 60000 });
	await page
		.getByRole("button", { name: "Enable automatic refills" })
		.waitFor();
	assert.equal(
		await page.getByLabel("Include channels I watch regularly").isChecked(),
		false,
	);
	await page.getByRole("button", { name: "Import a local catalogue" }).click();
	assert.ok(await page.getByLabel("Independent video catalogue").isVisible());
	await page.getByText("Discover", { exact: true }).click();
	await examples.click();
	await cards.first().waitFor({ timeout: 60000 });
	const first = await cards.first().getAttribute("href");
	assert.equal(await cards.count(), 15);
	await page.getByText("Save", { exact: true }).first().click();
	await examples.click();
	await page.getByText("Remove", { exact: true }).waitFor();
	const reload = performance.now();
	await page.reload();
	await examples.click();
	await cards.first().waitFor();
	console.log(
		"reload to visible cards ms",
		Math.round(performance.now() - reload),
	);
	assert.equal(await cards.first().getAttribute("href"), first);
	await page.getByText("Atlas", { exact: true }).click();
	await page.locator(".map circle").first().waitFor();
	await page.getByLabel("Focus an interest").selectOption("0");
	await page.locator(".trend span, .series rect").first().waitFor();
	await page.getByLabel("Focus an interest").selectOption("");
	await page.screenshot({ path: "artifacts/atlas.png" });
	await page.getByText("Watchlist", { exact: true }).click();
	assert.equal(await cards.count(), 1);
	await page.getByText("Settings", { exact: true }).click();
	assert.doesNotMatch(
		await page.locator("main").textContent(),
		/MiniLM|Run local replay/,
	);
	await page.getByLabel("Verify English audio at 100%").waitFor();
	await page.getByText("Discover", { exact: true }).click();
	if (await page.locator(".source-toggle").isVisible())
		await page.getByRole("button", { name: "Search", exact: true }).click();
	await page.getByText("Find more videos online").click();
	await page
		.locator('input[aria-label="Topic to share with public search"]')
		.fill("Pottery");
	if (bundled) {
		await page.getByText("Suggest topics offline").click();
		await page.getByText("porcelain", { exact: true }).waitFor();
	}
	assert.equal(
		await page.locator("details[open] input[type=checkbox]").isChecked(),
		false,
	);
	await page.getByText("Find more videos online").click();
	const search = page.locator(".youtube");
	await search.locator("summary").click();
	const opened = context.waitForEvent("page");
	await search.getByText("Keep search open", { exact: false }).click();
	const standalone = await opened;
	await standalone.getByRole("textbox").waitFor();
	assert.equal(new URL(standalone.url()).search, "?youtube");
	assert.equal(await standalone.getByRole("checkbox").isChecked(), false);
	assert.equal(await standalone.locator("article").count(), 0);
	await standalone.close();
	let queries = 0;
	await page.route("http://127.0.0.1:49321/youtube", (route) => {
		queries++;
		assert.deepEqual(route.request().postDataJSON(), {
			topic: "Pottery",
			consent: true,
		});
		return route.fulfill({
			json: {
				remaining: 2,
				videos: [
					{ id: "abcdefghijk", title: "Throwing clay", creator: "Studio" },
				],
			},
		});
	});
	await search.getByRole("textbox").fill("Pottery");
	if (bundled) {
		await search.getByText("Get ideas offline").click();
		await search.getByText("Related word · agateware", { exact: true }).click();
		assert.equal(await search.getByRole("textbox").inputValue(), "agateware");
		assert.equal(queries, 0);
		await search.getByRole("textbox").fill("Pottery");
	}
	await search.locator("button[type=submit]").click();
	assert.equal(queries, 0);
	await search.getByRole("checkbox").check();
	await search.locator("button[type=submit]").click();
	await search.getByText("Throwing clay").waitFor();
	assert.equal(queries, 1);
	await page.screenshot({ path: "artifacts/youtube.png" });
	assert.equal(
		await search.locator("li a").getAttribute("href"),
		"https://www.youtube.com/watch?v=abcdefghijk",
	);
	await search.locator("summary").click();
	// Exercise the real isolated content script and service worker against local HTML.
	const video = await context.newPage();
	await video.route("**/*", (route) =>
		route.fulfill({
			contentType: "text/html",
			body: '<body><script>setTimeout(()=>document.body.innerHTML=`<ytd-watch-metadata><div id="title"><h1>Synthetic sample</h1></div><div id="owner"><div id="channel-name"><a>Sample studio</a></div></div></ytd-watch-metadata>`,250)</script></body>',
		}),
	);
	await video.goto(first);
	await video.locator("#sift-feedback").waitFor();
	await video.keyboard.press("Tab");
	await video.keyboard.press("Tab");
	await video.keyboard.press("Enter");
	await page.waitForFunction(
		async () => {
			const post = async (path, token = "") =>
				(
					await fetch(`http://127.0.0.1:49321/${path}`, {
						method: "POST",
						body: "{}",
						headers: { Authorization: `Bearer ${token}` },
					})
				).json();
			return (
				(await post("state", (await post("session")).token)).feed.length === 14
			);
		},
		null,
		{ timeout: 15000, polling: 300 },
	);
	await page.reload();
	await examples.click();
	await cards.first().waitFor();
	await page.getByText("Settings", { exact: true }).click();
	await page.getByText("Recent feedback").click();
	await page
		.locator("details p")
		.filter({ hasText: "reject" })
		.getByText("Undo")
		.click();
	await page.getByText("Undone", { exact: true }).waitFor();
	await page.getByText("Import & data", { exact: true }).click();
	const download = page.waitForEvent("download");
	await page.getByText("Export", { exact: true }).click();
	const artifact = await download;
	const exported = JSON.parse(
		await (await import("node:fs/promises")).readFile(
			await artifact.path(),
			"utf8",
		),
	);
	assert.equal(exported.events.length, 10);
	assert.equal(
		exported.actions.filter((a) => a.kind === "reject" && a.active === 1)
			.length,
		0,
	);
	assert.equal(exported.public_cache, undefined);
	await page.getByText("Private export prepared").waitFor();
	await page.getByRole("button", { name: "Watchlist", exact: true }).click();
	await page.getByLabel("Filter saved videos").fill("no-such-saved-video");
	await page.getByText(/No matches/).waitFor();
	await page.getByLabel("Filter saved videos").fill("");
	assert.equal(await page.locator("article").count(), 1);
	await page.getByRole("button", { name: "Settings", exact: true }).click();
	await page.getByLabel("Load thumbnails from YouTube").uncheck();
	await page.getByText("Save preferences", { exact: true }).click();
	await page.getByText("Preferences saved").waitFor();
	await page.getByText("Import & data", { exact: true }).click();
	const catalogue = [
		"Pottery glazing",
		"Jazz improvisation",
		"Medieval castles",
		"How dolphins swim",
		"Atmospheric optics",
		"Bread recipes",
		"The space race",
		"Ancient Roman roads",
		"Violin tuning",
		"Solar panels",
		"Knitting socks",
		"Folding paper cranes",
		"Car repairs",
		"Garden design",
		"Learning Spanish",
	].map((title, i) => ({
		id: `example00${String(i).padStart(2, "0")}`,
		title,
		creator: `Example ${i}`,
		language: "en",
	}));
	await page.getByLabel("Independent video catalogue").setInputFiles({
		name: "synthetic.json",
		mimeType: "application/json",
		buffer: Buffer.from(JSON.stringify(catalogue)),
	});
	await page.getByText(/Added 15 of 15/).waitFor();
	await page.getByRole("button", { name: "Discover", exact: true }).click();
	await page.getByRole("button", { name: "Refresh picks" }).click();
	// This fixture has no recurring channels or recent repeat watches.
	await page.getByText(/Previous selection kept/).waitFor();
	await page.getByText("Bring your history up to date").waitFor();
	await page.getByRole("button", { name: "Try 75% exploration" }).click();
	await page.getByText("Updated for 75% exploration.").waitFor();
	assert.equal(await page.locator("#intensity").inputValue(), "75");
	assert.ok((await page.locator(".picks article").count()) > 0);
	// The tiny original pool can be exhausted by the 75% page. Add an
	// independent second set so a strict 100% page never has to reuse IDs.
	const firstMix = new Set(
		await cards.evaluateAll((links) => links.map((a) => a.href)),
	);
	await page.getByText("Settings", { exact: true }).click();
	await page.getByText("Import & data", { exact: true }).click();
	const second = [
		"Tuning a mountain bike",
		"Building a backyard observatory",
		"Embroidery for beginners",
		"Inside a modern locomotive",
		"How to repair a vintage camera",
		"Wild mushroom photography",
		"The lost cities of the Andes",
		"An introduction to typography",
		"Meteor shower time lapse",
		"The history of the printed book",
		"Hiking in the Alps",
		"Factory automation explained",
		"Why bridges sway",
		"Japanese garden lanterns",
		"How a microscope works",
	].map((title, i) => ({
		title,
		id: "example01" + String(i).padStart(2, "0"),
		creator: "Second studio " + i,
		language: "en",
	}));
	await page.getByLabel("Independent video catalogue").setInputFiles({
		name: "second.json",
		mimeType: "application/json",
		buffer: Buffer.from(JSON.stringify(second)),
	});
	await page.getByText(/Added 15 of 15/).waitFor();
	await page.getByRole("button", { name: "Discover", exact: true }).click();
	await page.locator("#intensity").press("End");
	await page.getByText("Updated for 100% exploration.").waitFor();
	assert.equal(await page.locator("article img").count(), 0);
	const fresh = await cards.first().getAttribute("href");
	assert.ok(fresh.includes("example0"));
	for (const url of await cards.evaluateAll((links) =>
		links.map((a) => a.href),
	))
		assert.ok(!firstMix.has(url));
	// Reopen the same synthetic catalogue after a full engine restart.
	// Only the child created by this test is ever stopped.
	await stopFixture();
	if (await health()) throw Error("Fixture port is occupied");
	const cold = performance.now();
	engine = startEngine(true);
	await waitReady();
	const ready = performance.now();
	await page.reload();
	await cards.first().waitFor();
	console.log(
		"cold engine and visible cards ms",
		Math.round(ready - cold),
		Math.round(performance.now() - cold),
	);
	assert.equal(await cards.first().getAttribute("href"), fresh);
	assert.equal(await page.locator("article img").count(), 0);
	await page.getByRole("button", { name: "Settings", exact: true }).click();
	await page.getByText("Import & data", { exact: true }).click();
	page.once("dialog", (dialog) => dialog.accept());
	await page.getByText("Delete data").click();
	await page.getByText("Local data deleted").waitFor();
	await page.reload();
	await page.locator("input[type=file]").waitFor();
	assert.equal(await cards.count(), 0);
	console.log(
		process.env.SIFT_TEST_BROWSER_PATH
			? "Chrome for Testing"
			: process.env.SIFT_BROWSER || "Chromium",
		"smoke passed",
	);
} finally {
	await context?.close();
	await stopFixture();
}
