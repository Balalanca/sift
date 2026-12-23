import assert from "node:assert/strict";
import test from "node:test";
import worker, { Budget, day } from "../gateway/dist/index.mjs";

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
