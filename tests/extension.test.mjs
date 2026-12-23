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
	d.querySelector("article button").click();
	await tick();
	assert.ok(calls.includes("action"));
	const tabs = d.querySelectorAll("nav button");
	tabs[1].click();
	assert.ok(d.querySelector(".map circle"));
	tabs[2].click();
	assert.match(d.body.textContent, /Save a discovery/);
	tabs[3].click();
	assert.ok(d.querySelector("input[type=file]"));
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
		feed: [{ id: "abcdefghijk", creator: "Artist", title: "A sketch" }],
		interests: [],
		languages: {},
		saved: [],
		blocks: [],
		remaining: 8,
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
	click("Refresh");
	await tick();
	assert.match(d.body.textContent, /Previous selection kept/);
	assert.equal(d.querySelector("details").open, true);
	click("Settings");
	d.querySelector("input[type=text]").value = "spoilers";
	const range = d.querySelector("input[type=range]");
	range.value = "45";
	range.dispatchEvent(new w.Event("change"));
	await tick();
	assert.equal(changes.length, 0);
	click("Save preferences");
	await tick();
	assert.deepEqual(changes, [
		{
			...state.settings,
			exploration: 45,
			languages: "en",
			suppress: "spoilers",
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
