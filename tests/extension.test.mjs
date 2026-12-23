import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import { JSDOM } from "jsdom";

const read = (file) => readFileSync(`extension/dist/${file}`, "utf8");
const tick = () => new Promise((r) => setTimeout(r, 15));
function popup(url) {
	const { window } = new JSDOM(read("popup.html"), {
		runScripts: "outside-only",
		url,
	});
	window.Headers = Headers;
	window.scrollTo = () => {};
	return window;
}
test("manifest identity matches service", () => {
	const m = JSON.parse(read("manifest.json"));
	const id = createHash("sha256")
		.update(Buffer.from(m.key, "base64"))
		.digest("hex")
		.slice(0, 32)
		.replace(/./g, (x) => String.fromCharCode(97 + parseInt(x, 16)));
	assert.ok(readFileSync("backend/sift/api.py", "utf8").includes(id));
	assert.deepEqual(m.permissions, ["nativeMessaging"]);
	const host = JSON.parse(
		readFileSync("packaging/windows/native.json", "utf8"),
	);
	assert.deepEqual(host.allowed_origins, [`chrome-extension://${id}/`]);
	assert.equal(host.path, "Sift.exe");
});
test("navigation, Atlas, safe titles, feedback and no automatic refresh", async () => {
	const w = popup();
	const calls = [];
	const state = {
		stats: { events: 1 },
		settings: { exploration: 70 },
		feed: [{ id: "abcdefghijk", title: "<b>unsafe</b>", creator: "Studio" }],
		interests: [
			{
				label: "Art",
				strength: 1,
				state: "Established",
				support: 2,
				links: [],
			},
		],
		saved: [],
		blocks: [],
		languages: {},
	};
	w.fetch = async (url) => {
		const route = url.split("/").pop();
		calls.push(route);
		return Response.json(route === "session" ? { token: "testing" } : state);
	};
	w.eval(read("popup.js"));
	await tick();
	const d = w.document;
	assert.deepEqual(calls, ["session", "state"]);
	assert.ok(d.querySelector("article a"));
	assert.equal(d.querySelector("article b"), null);
	const actions = [];
	w.fetch = async (url, options) => {
		if (url.endsWith("/action")) {
			const data = JSON.parse(options.body);
			actions.push([data.kind, data.expected]);
			state.liked = data.kind === "worth" ? [data.id] : [];
			return Response.json({ changed: true });
		}
		return Response.json(state);
	};
	const rate = () => d.querySelector("article button");
	rate().click();
	await tick();
	assert.equal(rate().ariaPressed, "true");
	rate().click();
	await tick();
	assert.equal(rate().ariaPressed, "false");
	assert.deepEqual(actions, [
		["worth", undefined],
		["undo", "worth"],
	]);
	const tabs = d.querySelectorAll("nav button");
	tabs[1].click();
	assert.ok(d.querySelector(".map circle"));
	tabs[2].click();
	assert.match(d.body.textContent, /Save a discovery/);
	tabs[3].click();
	assert.ok(d.querySelector("input[type=file]"));
	w.close();
});
test("stalled startup releases the animation and offers a manual retry", async () => {
	const w = popup();
	const d = w.document;
	let reads = 0;
	w.fetch = async (url, options) => {
		if (url.endsWith("/session")) return Response.json({ token: "fixture" });
		reads++;
		assert.ok(options.signal);
		throw new w.DOMException("Timed out", "TimeoutError");
	};
	w.eval(read("popup.js"));
	assert.ok(d.body.classList.contains("starting"));
	await tick();
	assert.equal(reads, 1);
	assert.ok(!d.body.classList.contains("starting"));
	const retry = d.querySelector("#notice button");
	assert.equal(retry.textContent, "Retry");
	retry.click();
	assert.ok(d.body.classList.contains("starting"));
	await tick();
	assert.equal(reads, 2);
	assert.ok(!d.body.classList.contains("starting"));
	w.close();
});
test("offline recovery prompt", async () => {
	const w = popup();
	w.fetch = async () => {
		throw new w.TypeError();
	};
	w.eval(read("popup.js"));
	await tick();
	assert.match(w.document.body.textContent, /Retry/);
	assert.equal(w.document.body.classList.contains("starting"), false);
	w.close();
});
test("YouTube single page navigation without passive messages", () => {
	const { window: w } = new JSDOM(
		'<ytd-watch-metadata><div id="title"></div></ytd-watch-metadata>',
		{
			url: "https://www.youtube.com/watch?v=abcdefghijk",
			runScripts: "outside-only",
		},
	);
	w.eval(read("content.js"));
	const navigate = () =>
		w.document.dispatchEvent(new w.Event("yt-navigate-finish"));
	navigate();
	assert.equal(w.document.querySelectorAll("#sift-feedback").length, 1);
	w.history.pushState({}, "", "/watch?v=12345678901");
	navigate();
	assert.equal(
		w.document.querySelector("#sift-feedback").dataset.id,
		"12345678901",
	);
	w.history.pushState({}, "", "/");
	navigate();
	assert.equal(w.document.querySelector("#sift-feedback"), null);
	w.close();
});
test("YouTube search requires consent, preserves order and survives quota errors", async () => {
	const w = popup();
	const queries = [];
	w.fetch = async (url, options) => {
		if (url.endsWith("/session")) return Response.json({ token: "testing" });
		if (url.endsWith("/state"))
			return Response.json({
				gateway: true,
				stats: { events: 0 },
				interests: [],
				feed: [],
			});
		assert.ok(url.endsWith("/youtube"));
		queries.push(JSON.parse(options.body));
		if (queries.length > 1)
			return Response.json({ detail: "Daily limit reached" }, { status: 429 });
		return Response.json({
			remaining: 1,
			videos: [
				{ id: "abcdefghijk", title: "<b>Zulu</b>", creator: "A" },
				{ id: "12345678901", title: "Alpha", creator: "B" },
			],
		});
	};
	w.eval(read("popup.js"));
	await tick();
	const form = w.document.querySelector(".youtube form");
	assert.equal(
		w.document.querySelector(".youtube > a").getAttribute("href"),
		"popup.html?youtube",
	);
	const submit = () =>
		form.dispatchEvent(new w.Event("submit", { cancelable: true }));
	form.querySelector("input").value = " pottery ";
	submit();
	assert.equal(queries.length, 0);
	form.querySelector("[type=checkbox]").checked = true;
	submit();
	submit();
	await tick();
	assert.deepEqual(queries, [{ topic: "pottery", consent: true }]);
	assert.deepEqual(
		[...w.document.querySelectorAll("li a")].map((a) => a.textContent),
		["<b>Zulu</b>", "Alpha"],
	);
	assert.equal(w.document.querySelector("li b"), null);
	assert.match(form.textContent, /1 new search left/);
	submit();
	await tick();
	assert.match(form.textContent, /Daily limit reached/);
	assert.equal(w.document.querySelectorAll("li a").length, 2);
	w.close();
});
test("standalone search stays local until a new explicit submission", async () => {
	const w = popup("https://example.test/popup.html?youtube");
	const calls = [];
	w.fetch = async (url) => {
		calls.push(url.split("/").pop());
		return Response.json(
			url.endsWith("/session") ? { token: "testing" } : { gateway: true },
		);
	};
	w.eval(read("popup.js"));
	await tick();
	const d = w.document;
	assert.deepEqual(calls, ["session", "state"]);
	assert.equal(d.querySelector("nav").hidden, true);
	assert.ok(d.querySelector(".youtube").open);
	assert.equal(d.querySelector("input[type=checkbox]").checked, false);
	assert.equal(d.querySelector("input[type=text]").value, "");
	assert.equal(d.querySelector("article"), null);
	w.close();
});
test("preferences save together and text-only cards never create thumbnail requests", async () => {
	const w = popup();
	const d = w.document;
	const state = {
		settings: {
			exploration: 70,
			languages: "en",
			shorts: false,
			suppress: "",
			thumbnails: false,
		},
		stats: { events: 1 },
		feed: [
			{
				id: "abcdefghijk",
				creator: "Artist",
				title: "A sketch",
				reason: "Explore a new subject • New creator",
			},
		],
		interests: [],
		languages: {},
		saved: [],
		blocks: [],
		remaining: 8,
	};
	let reloads = 0;
	state.engine_version = "0.9.7";
	w.chrome = {
		runtime: {
			getManifest: () => ({ version: "0.7.0" }),
			reload: () => reloads++,
		},
	};
	const changes = [];
	w.fetch = async (url, options) => {
		if (url.endsWith("/session")) return Response.json({ token: "test" });
		if (url.endsWith("/settings")) changes.push(JSON.parse(options.body));
		if (url.endsWith("/refresh")) return Response.json({ added: 0 });
		return Response.json(state);
	};
	w.eval(read("popup.js"));
	await tick();
	assert.equal(d.querySelector("article img"), null);
	const click = (name) =>
		[...d.querySelectorAll("button")]
			.find((b) => b.textContent === name)
			.click();
	assert.match(d.body.textContent, /Sift versions differ/);
	assert.equal(
		d.querySelector(".mix").textContent,
		"1 new angle · 1 new channel",
	);
	const slider = d.querySelector("#intensity");
	slider.value = "50";
	slider.dispatchEvent(new w.Event("input"));
	assert.equal(
		d.querySelector(".mix").textContent,
		"8 new angles on familiar channels",
	);
	slider.value = "70";
	slider.dispatchEvent(new w.Event("input"));
	click("Reload Sift");
	assert.equal(reloads, 1);
	click("Refresh");
	await tick();
	assert.match(d.body.textContent, /Previous selection kept/);
	assert.equal(d.querySelector("details").open, true);
	click("Settings");
	d.querySelector("input[type=text]").value = "spoilers";
	const filter = (name) =>
		[...d.querySelectorAll("label")]
			.find((l) => l.textContent === name)
			.querySelector("input");
	filter("Show less often").value = "Pottery";
	filter("Show rarely").value = "  Origami  ";
	const refill = [...d.querySelectorAll("label")]
		.find((l) => l.textContent.includes("Automatic refills"))
		.querySelector("input");
	const regular = [...d.querySelectorAll("label")]
		.find((l) => l.textContent.includes("watch regularly"))
		.querySelector("input");
	const archive = [...d.querySelectorAll("label")]
		.find((l) => l.textContent.includes("older uploads"))
		.querySelector("input");
	assert.equal(archive.disabled, true);
	assert.equal(refill.checked, false);
	refill.click();
	assert.equal(archive.disabled, true);
	regular.click();
	assert.equal(archive.disabled, false);
	archive.click();
	assert.equal(archive.checked, true);
	regular.click();
	assert.equal(archive.checked, false);
	assert.equal(archive.disabled, true);
	assert.equal(d.querySelector("input[type=range]"), null);
	assert.doesNotMatch(d.body.textContent, /MiniLM|Run local replay/);
	await tick();
	assert.equal(changes.length, 0);
	click("Save preferences");
	await tick();
	assert.deepEqual(changes, [
		{
			...state.settings,
			exploration: 70,
			audio_check: false,
			replenish: true,
			creator_feeds: false,
			older_uploads: false,
			related_feeds: false,
			languages: "en",
			suppress: "spoilers",
			less_often: "Pottery",
			rarely: "Origami",
		},
	]);
	w.close();
});
test("Watchlist filters locally and limits initial rendering", async () => {
	const w = popup();
	const d = w.document;
	const calls = [];
	const state = {
		settings: { exploration: 70, thumbnails: false },
		stats: { events: 0 },
		feed: [],
		interests: [],
		saved: Array.from({ length: 24 }, (_, i) => ({
			id: String(i).padStart(11, "0"),
			title: `Work ${i}`,
			creator: i === 23 ? "Artist" : "Studio",
		})),
	};
	w.fetch = async (url) => {
		calls.push(url.split("/").pop());
		return Response.json(url.endsWith("/session") ? { token: "test" } : state);
	};
	w.eval(read("popup.js"));
	await tick();
	d.querySelectorAll("nav button")[2].click();
	assert.equal(d.querySelectorAll("article").length, 20);
	[...d.querySelectorAll("button")]
		.find((b) => b.textContent === "Show 20 more")
		.click();
	assert.equal(d.querySelectorAll("article").length, 24);
	const filter = d.querySelector("input[type=search]");
	filter.value = "artist";
	filter.dispatchEvent(new w.Event("input"));
	assert.equal(d.querySelectorAll("article").length, 1);
	assert.match(d.querySelector("article").textContent, /Work 23/);
	assert.deepEqual(calls, ["session", "state"]);
	w.close();
});
test("drafts combine aggregate interests locally, exclude title fragments and reset consent", async () => {
	const w = popup("https://example.test/popup.html?youtube");
	const d = w.document;
	const calls = [];
	const interests = [
		["woodwork", "Established", 4],
		["birds", "Dormant", 3],
		["clay", "Emerging", 4],
		["sensitive", "Provisional", 0],
		["ignored", "Temporary", 4],
	].map(([label, state, support]) => ({ label, state, support }));
	w.fetch = async (url) => {
		calls.push(url.split("/").pop());
		return Response.json(
			url.endsWith("/session")
				? { token: "test" }
				: { gateway: true, interests },
		);
	};
	w.eval(read("popup.js"));
	await tick();
	const press = (label) =>
		[...d.querySelectorAll("button")]
			.find((b) => b.textContent === label)
			.click();
	const checkbox = d.querySelector("input[type=checkbox]");
	checkbox.checked = true;
	press("Get ideas offline");
	await tick();
	const options = d.querySelector(".suggestions").textContent;
	assert.match(options, /Revisit · birds/);
	assert.match(options, /Growing interest · clay/);
	assert.doesNotMatch(options, /sensitive|ignored/);
	press("Connect interests · woodwork birds");
	assert.equal(d.querySelector("input[type=text]").value, "woodwork birds");
	assert.equal(checkbox.checked, false);
	assert.deepEqual(calls, ["session", "state"]);
	w.close();
});

test("first feed waits for opt-in and inventory before refreshing", async () => {
	const w = popup();
	const state = {
		stats: { events: 3 },
		settings: {
			exploration: 30,
			replenish: false,
			creator_feeds: false,
			rarely: "Origami",
		},
		metrics: { batches: 1 },
		feed: [],
		interests: [],
		sample: 3,
		has_inventory: false,
		remaining: 8,
		catalogue: 20,
	};
	const mutations = [];
	w.fetch = async (url, options) => {
		const path = url.split("/").pop();
		if (path === "session") return Response.json({ token: "test" });
		if (path === "state") return Response.json(state);
		mutations.push(path);
		if (path === "settings") {
			state.settings = JSON.parse(options.body);
			state.has_inventory = true;
		}
		return Response.json({ added: 1 });
	};
	w.eval(read("popup.js"));
	await tick();
	assert.deepEqual(mutations, []);
	const enable = [...w.document.querySelectorAll("button")].find(
		(b) => b.textContent === "Enable automatic refills",
	);
	enable.click();
	await tick();
	assert.deepEqual(mutations, ["settings"]);
	assert.equal(state.settings.creator_feeds, false);
	assert.equal(state.settings.replenish, true);
	assert.equal(state.settings.rarely, "Origami");
	for (let i = 0; i < 180 && mutations.length < 2; i++) await tick();
	assert.deepEqual(mutations, ["settings", "refresh"]);
	assert.equal(
		w.document.querySelector("#notice").textContent,
		"Your feed is ready.",
	);
	w.close();
});
