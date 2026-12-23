import assert from "node:assert/strict";
import test from "node:test";
import worker, { Budget, day } from "../gateway/dist/index.mjs";

test("audio checks fail closed and have a separate daily budget", async (t) => {
	const { request, storage, install } = harness();
	const token = await install();
	const check = (ids) => request({ ids }, token, "192.0.2.1", "/audio");
	const ids = ["abcdefghijk", "lmnopqrstuv", "01234567890"];
	const upstream = t.mock.method(globalThis, "fetch", async (url) => {
		assert.equal(url.pathname, "/youtube/v3/videos");
		assert.equal(url.searchParams.get("id"), ids.join(","));
		return Response.json({
			items: [
				{ id: ids[0], snippet: { defaultAudioLanguage: "en-US" } },
				{ id: ids[1], snippet: { defaultAudioLanguage: "es" } },
				{ id: ids[2], snippet: {} },
				{ id: "foreign0000", snippet: { defaultAudioLanguage: "en" } },
			],
		});
	});
	assert.equal((await check(["bad"])).status, 400);
	assert.equal((await check([ids[0], ids[0]])).status, 400);
	assert.deepEqual((await (await check(ids)).json()).english, [ids[0]]);
	assert.equal(storage.has("budget-v2"), false);
	const usage = storage.get("audio-v1");
	const key = Object.keys(usage.clients)[0];
	usage.clients[key] = 100;
	assert.equal((await check(ids)).status, 429);
	usage.clients[key] = 1;
	usage.total = 500;
	assert.equal((await check(ids)).status, 429);
	assert.equal(upstream.mock.callCount(), 1);
	assert.ok(!JSON.stringify([...storage]).includes(ids[0]));
});
test("Pacific quota day crosses midnight", () => {
	assert.equal(
		day(new Date("2025-01-02T07:59Z")),
		day(new Date("2025-01-01T22:00Z")),
	);
	assert.notEqual(
		day(new Date("2025-01-02T08:00Z")),
		day(new Date("2025-01-01T22:00Z")),
	);
});
function harness() {
	const storage = new Map();
	let alarm = null,
		queue = Promise.resolve();
	const ctx = {
		storage: {
			get: async (k) => structuredClone(storage.get(k)),
			put: async (k, v) => storage.set(k, structuredClone(v)),
			getAlarm: async () => alarm,
			setAlarm: async (at) => {
				alarm = at;
			},
			list: async ({ prefix }) =>
				new Map([...storage].filter(([k]) => k.startsWith(prefix))),
			delete: async (keys) => {
				for (const key of keys) storage.delete(key);
			},
		},
		blockConcurrencyWhile(fn) {
			queue = queue.then(fn);
			return queue;
		},
	};
	const env = { YOUTUBE_KEY: "test-only", GLOBAL_LIMIT: "2" };
	const budget = new Budget(ctx, env);
	env.BUDGET = { getByName: () => budget };
	const request = (body, token = "", ip = "192.0.2.1", route = "/search") => {
		const data = JSON.stringify(body);
		return worker.fetch(
			new Request(`https://example.test${route}`, {
				method: "POST",
				body: data,
				headers: {
					"content-length": String(data.length),
					"cf-connecting-ip": ip,
					authorization: `Bearer ${token}`,
				},
			}),
			env,
		);
	};
	const install = async (ip) =>
		request({}, "", ip, "/install")
			.then((r) => r.json())
			.then((r) => r.token);
	return { storage, request, install, budget, env };
}
test("provisioning is bounded and credentials are revocable", async () => {
	const { env, request, install, storage } = harness();
	const token = await install();
	assert.equal(token.length, 64);
	assert.equal((await request({ query: "music" })).status, 401);
	assert.equal(
		(await request({ query: "music", history: [] }, token)).status,
		400,
	);
	env.REVOKED = Object.keys(storage.get("registry").tokens)[0];
	assert.equal((await request({ query: "music" }, token)).status, 403);
	await install();
	await install();
	assert.equal(await install(), undefined);
	assert.equal(JSON.stringify([...storage]).includes(token), false);
});
test("concurrent searches coalesce and honor a shared budget", async (t) => {
	const { storage, request, install, budget } = harness();
	const upstream = t.mock.method(globalThis, "fetch", async () =>
		Response.json({
			items: [
				{
					id: { videoId: "abcdefghijk" },
					snippet: { title: "One", channelTitle: "Studio" },
				},
			],
		}),
	);
	const tokens = await Promise.all(
		Array.from({ length: 10 }, (_, i) => install(`192.0.2.${i}`)),
	);
	const hits = await Promise.all(
		tokens.map((token) => request({ query: "Ocean" }, token)),
	);
	assert.ok(hits.every((r) => r.ok));
	assert.equal(upstream.mock.callCount(), 1);
	const all = await Promise.all(
		tokens.map((token, i) => request({ query: `pottery ${i}` }, token)),
	);
	assert.equal(all.filter((r) => r.ok).length, 1);
	assert.equal(upstream.mock.callCount(), 2);
	assert.equal(JSON.stringify([...storage]).includes("test-only"), false);
	await budget.alarm();
	assert.ok(![...storage.keys()].some((k) => k.startsWith("result:")));
});
test("per-installation cooldown applies to consecutive misses", async (t) => {
	const { request, install } = harness();
	const token = await install();
	t.mock.method(globalThis, "fetch", async () => Response.json({ items: [] }));
	assert.equal((await request({ query: "first" }, token)).status, 200);
	assert.equal((await request({ query: "second" }, token)).status, 429);
});
test("provider exhaustion stops other clients before more upstream calls", async (t) => {
	const { request, install } = harness();
	const upstream = t.mock.method(
		globalThis,
		"fetch",
		async () => new Response("private diagnostics", { status: 403 }),
	);
	for (let i = 0; i < 2; i++) {
		const response = await request({ query: "music" }, await install());
		assert.equal(response.status, 429);
		assert.deepEqual(await response.json(), { status: 429 });
	}
	assert.equal(upstream.mock.callCount(), 1);
});

test("uploads constrain channel, duration, language, credentials and independent quota", async (t) => {
	const { request, storage, install } = harness();
	const token = await install();
	const channel = "UC" + "a".repeat(22);
	const check = (uploads) =>
		request({ uploads }, token, "192.0.2.1", "/uploads");
	const ids = ["abcdefghijk", "lmnopqrstuv", "01234567890", "foreign0000"];
	const mock = t.mock.method(globalThis, "fetch", async (url) => {
		if (url.pathname.endsWith("/channels")) {
			assert.equal(url.searchParams.get("id"), channel);
			return Response.json({
				items: [
					{
						contentDetails: {
							relatedPlaylists: { uploads: "UU" + "a".repeat(22) },
						},
					},
				],
			});
		}
		if (url.pathname.endsWith("/playlistItems")) {
			assert.equal(url.searchParams.get("pageToken"), "abc");
			return Response.json({
				nextPageToken: "def",
				items: ids.map((videoId) => ({ contentDetails: { videoId } })),
			});
		}
		assert.equal(url.pathname, "/youtube/v3/videos");
		return Response.json({
			items: ids.map((id, i) => ({
				id,
				snippet: {
					title: "A pottery class",
					channelId: i === 3 ? "other" : channel,
					channelTitle: "Studio",
					defaultAudioLanguage: i === 1 ? "de" : "en",
					liveBroadcastContent: "none",
				},
				contentDetails: { duration: i === 2 ? "PT1M" : "PT9M2S" },
				status: { privacyStatus: "public" },
			})),
		});
	});
	assert.equal((await check({ channel: "bad", page: "" })).status, 400);
	assert.equal((await check({ channel, page: "abc", other: 1 })).status, 400);
	assert.equal((await check({ channel, page: "?key=" })).status, 400);
	const result = await check({ channel, page: "abc" });
	assert.equal(result.status, 200);
	assert.deepEqual(await result.json(), {
		videos: [
			{ id: ids[0], title: "A pottery class", creator: "Studio", seconds: 542 },
		],
		next: "def",
	});
	const usage = storage.get("uploads-v1");
	assert.equal(usage.total, 3);
	const client = Object.keys(usage.clients)[0];
	usage.clients[client] = 39;
	assert.equal((await check({ channel, page: "abc" })).status, 429);
	usage.clients[client] = 3;
	usage.total = 198;
	assert.equal((await check({ channel, page: "abc" })).status, 429);
	assert.equal(mock.mock.callCount(), 3);
	assert.ok(!JSON.stringify([...storage]).includes(channel));
});
