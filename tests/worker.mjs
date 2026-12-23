// Exercise workerd and SQLite inside Miniflare. Replace every outbound fetch.

import assert from "node:assert/strict";
import { convertV4MiniflareOptions, Miniflare, Response } from "miniflare";

let calls = 0;
const runtime = new Miniflare(
	convertV4MiniflareOptions({
		modules: true,
		scriptPath: "gateway/dist/index.mjs",
		compatibilityDate: "2026-01-15",
		cf: false,
		bindings: { YOUTUBE_KEY: "test-only", GLOBAL_LIMIT: "1" },
		durableObjects: { BUDGET: { className: "Budget", useSQLite: true } },
		outboundService: async (request) => {
			assert.equal(new URL(request.url).hostname, "www.googleapis.com");
			assert.equal(request.headers.get("x-goog-api-key"), "test-only");
			calls++;
			return Response.json({
				items: [
					{
						id: { videoId: "abcdefghijk" },
						snippet: { title: "Example", channelTitle: "Test studio" },
					},
				],
			});
		},
	}),
);
try {
	const post = (path, body, token = "") =>
		runtime.dispatchFetch(`https://test.example/${path}`, {
			method: "POST",
			headers: {
				"CF-Connecting-IP": "192.0.2.1",
				"content-type": "application/json",
				authorization: `Bearer ${token}`,
			},
			body: JSON.stringify(body),
		});
	const tokens = [];
	for (let i = 0; i < 3; i++) {
		const r = await post("install", {});
		assert.equal(r.status, 200);
		tokens.push((await r.json()).token);
	}
	assert.equal((await post("install", {})).status, 429);
	const responses = await Promise.all(
		tokens.map((t) => post("search", { query: "test" }, t)),
	);
	for (const r of responses) {
		assert.equal(r.status, 200);
		const data = await r.json();
		assert.equal(data.videos[0].id, "abcdefghijk");
		assert.equal(data.remaining, 0);
	}
	assert.equal(
		(await post("search", { query: "different" }, tokens[1])).status,
		429,
	);
	assert.equal(calls, 1);
	console.log("workerd passed: 3 clients, 1 upstream call, quota enforced");
} finally {
	await runtime.dispose();
}
