type Env = {
	BUDGET: {
		getByName(name: string): { fetch(request: Request): Promise<Response> };
	};
	YOUTUBE_KEY: string;
	GLOBAL_LIMIT?: string;
	INSTALL_LIMIT?: string;
	REVOKED?: string;
};
type Store = {
	get<T>(key: string): Promise<T | undefined>;
	put(key: string, value: unknown): Promise<void>;
	getAlarm(): Promise<number | null>;
	setAlarm(timestamp: number): Promise<void>;
	list(options: { prefix: string }): Promise<Map<string, unknown>>;
	delete(keys: string[]): Promise<number>;
};
type State = {
	storage: Store;
	blockConcurrencyWhile<T>(fn: () => Promise<T>): Promise<T>;
};
type Video = { id: string; title: string; creator: string };
type Ledger = {
	day: string;
	total: number;
	clients: Record<string, number>;
	last: Record<string, number>;
	blockedUntil: number;
	failures: number;
};
type Registry = {
	day: string;
	networks: Record<string, number>;
	tokens: Record<string, number>;
};
const fail = (status: number) => Response.json({ status }, { status });
const hex = (bytes: Uint8Array) =>
	Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
async function digest(text: string) {
	return hex(
		new Uint8Array(
			await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)),
		),
	);
}
export function day(now: Date) {
	return new Intl.DateTimeFormat("en-CA", {
		timeZone: "America/Los_Angeles",
		dateStyle: "short",
	}).format(now);
}
export default {
	async fetch(req: Request, env: Env) {
		const path = new URL(req.url).pathname;
		if (
			req.method !== "POST" ||
			!["/install", "/search", "/audio", "/uploads"].includes(path)
		)
			return fail(404);
		const size = Number(req.headers.get("content-length"));
		if (
			!Number.isInteger(size) ||
			size <= 0 ||
			size > (path === "/audio" ? 800 : 512)
		)
			return fail(413);
		if (!env.YOUTUBE_KEY) return fail(503);
		try {
			return await env.BUDGET.getByName("global").fetch(req);
		} catch {
			return fail(503);
		}
	},
};
export class Budget {
	constructor(
		private ctx: State,
		private env: Env,
	) {}
	async alarm() {
		const keys = [
			...(await this.ctx.storage.list({ prefix: "result:" })).keys(),
		];
		if (keys.length) await this.ctx.storage.delete(keys);
	}
	private issue(req: Request) {
		return this.ctx.blockConcurrencyWhile(async () => {
			const today = day(new Date());
			const ip = req.headers.get("cf-connecting-ip");
			if (!ip) return fail(403);
			const network = await digest(`${today}:${ip}`);
			const registry = (await this.ctx.storage.get<Registry>("registry")) ?? {
				day: today,
				networks: {},
				tokens: {},
			};
			if (registry.day !== today) {
				registry.day = today;
				registry.networks = {};
			}
			const now = Date.now();
			for (const [key, expiry] of Object.entries(registry.tokens))
				if (expiry < now) delete registry.tokens[key];
			if (
				(registry.networks[network] ?? 0) >= 3 ||
				Object.keys(registry.tokens).length >= 256
			)
				return fail(429);
			const token = hex(crypto.getRandomValues(new Uint8Array(32)));
			registry.tokens[await digest(token)] = now + 30 * 86400000;
			registry.networks[network] = (registry.networks[network] ?? 0) + 1;
			await this.ctx.storage.put("registry", registry);
			return Response.json(
				{ token },
				{ headers: { "Cache-Control": "no-store" } },
			);
		});
	}
	private uploads(channel: string, page: string, client: string) {
		return this.ctx.blockConcurrencyWhile(async () => {
			const today = day(new Date());
			let usage = await this.ctx.storage.get<Ledger>("uploads-v1");
			if (!usage || usage.day !== today)
				usage = {
					day: today,
					total: 0,
					clients: {},
					last: {},
					blockedUntil: 0,
					failures: 0,
				};
			// Reserve all three upstream calls before fetching, including on failure.
			if (
				usage.total + 3 > 200 ||
				(usage.clients[client] ?? 0) + 3 > 40 ||
				usage.blockedUntil > Date.now()
			)
				return fail(429);
			usage.total += 3;
			usage.clients[client] = (usage.clients[client] ?? 0) + 3;
			await this.ctx.storage.put("uploads-v1", usage);
			const get = async (resource: string, params: Record<string, string>) => {
				const url = new URL(
					"https://www.googleapis.com/youtube/v3/" + resource,
				);
				url.search = new URLSearchParams(params).toString();
				const res = await fetch(url, {
					headers: { "X-Goog-Api-Key": this.env.YOUTUBE_KEY },
					signal: AbortSignal.timeout(4500),
					redirect: "manual",
				});
				if (!res.ok) {
					if (res.status === 403 || res.status === 429) {
						usage.blockedUntil = Date.now() + 3600000;
						await this.ctx.storage.put("uploads-v1", usage);
					}
					throw new Error("Cannot fetch uploads");
				}
				return res.json();
			};
			try {
				const channels = (await get("channels", {
					id: channel,
					part: "contentDetails",
					fields: "items(contentDetails/relatedPlaylists/uploads)",
				})) as {
					items: {
						contentDetails: { relatedPlaylists: { uploads: string } };
					}[];
				};
				const playlist =
					channels.items[0]?.contentDetails.relatedPlaylists.uploads;
				if (!playlist || !/^UU[\w-]{22}$/.test(playlist)) return fail(404);
				const entries = (await get("playlistItems", {
					part: "contentDetails",
					playlistId: playlist,
					maxResults: "50",
					fields: "nextPageToken,items(contentDetails/videoId)",
					...(page ? { pageToken: page } : {}),
				})) as {
					nextPageToken?: string;
					items: { contentDetails: { videoId: string } }[];
				};
				const ids = entries.items
					.map((v) => v.contentDetails.videoId)
					.filter((id) => /^[\w-]{11}$/.test(id))
					.slice(0, 50);
				const videos = [];
				if (ids.length) {
					const data = (await get("videos", {
						part: "snippet,contentDetails,status",
						id: ids.join(","),
						fields:
							"items(id,snippet(title,channelId,channelTitle,defaultAudioLanguage,liveBroadcastContent),contentDetails(duration),status(privacyStatus))",
					})) as {
						items: {
							id: string;
							snippet: {
								title: string;
								channelId: string;
								channelTitle: string;
								defaultAudioLanguage?: string;
								liveBroadcastContent: string;
							};
							contentDetails: { duration: string };
							status: { privacyStatus: string };
						}[];
					};
					for (const v of data.items) {
						if (
							!ids.includes(v.id) ||
							v.snippet.channelId !== channel ||
							v.status.privacyStatus !== "public" ||
							v.snippet.liveBroadcastContent !== "none"
						)
							continue;
						if (
							v.snippet.defaultAudioLanguage &&
							!/^en(?:-[a-z0-9]+)*$/i.test(v.snippet.defaultAudioLanguage)
						)
							continue;
						const m = v.contentDetails.duration.match(
							/^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/,
						);
						if (!m) continue;
						const seconds =
							Number(m[1] || 0) * 3600 +
							Number(m[2] || 0) * 60 +
							Number(m[3] || 0);
						if (seconds > 180 && seconds <= 14400)
							videos.push({
								id: v.id,
								title: v.snippet.title,
								creator: v.snippet.channelTitle,
								seconds,
							});
					}
				}
				return Response.json(
					{ videos, next: entries.nextPageToken ?? "" },
					{ headers: { "Cache-Control": "no-store" } },
				);
			} catch {
				return fail(502);
			}
		});
	}
	private audio(ids: string[], client: string) {
		return this.ctx.blockConcurrencyWhile(async () => {
			const today = day(new Date());
			let usage = await this.ctx.storage.get<Ledger>("audio-v1");
			if (!usage || usage.day !== today)
				usage = {
					day: today,
					total: 0,
					clients: {},
					last: {},
					blockedUntil: 0,
					failures: 0,
				};
			if (
				usage.total >= 500 ||
				(usage.clients[client] ?? 0) >= 100 ||
				usage.blockedUntil > Date.now()
			)
				return fail(429);
			usage.total++;
			usage.clients[client] = (usage.clients[client] ?? 0) + 1;
			await this.ctx.storage.put("audio-v1", usage);
			const url = new URL("https://www.googleapis.com/youtube/v3/videos");
			url.search = new URLSearchParams({
				part: "snippet",
				id: ids.join(","),
				fields: "items(id,snippet(defaultAudioLanguage))",
			}).toString();
			try {
				const r = await fetch(url, {
					headers: { "X-Goog-Api-Key": this.env.YOUTUBE_KEY },
					signal: AbortSignal.timeout(6000),
					redirect: "manual",
				});
				if (r.status === 403 || r.status === 429) {
					usage.blockedUntil = Date.now() + 3600000;
					await this.ctx.storage.put("audio-v1", usage);
					return fail(429);
				}
				if (!r.ok) return fail(502);
				const data = (await r.json()) as {
					items: { id: string; snippet?: { defaultAudioLanguage?: string } }[];
				};
				const english = data.items
					.filter(
						(v) =>
							ids.includes(v.id) &&
							/^en(?:-[a-z0-9]+)*$/i.test(
								v.snippet?.defaultAudioLanguage ?? "",
							),
					)
					.map((v) => v.id);
				return Response.json(
					{ english },
					{ headers: { "Cache-Control": "no-store" } },
				);
			} catch {
				return fail(502);
			}
		});
	}
	async fetch(req: Request) {
		const body = (await req.json().catch(() => null)) as {
			query?: string;
			uploads?: { channel: string; page: string };
			ids?: string[];
		} | null;
		if (!body || typeof body !== "object" || Array.isArray(body))
			return fail(400);
		if (new URL(req.url).pathname === "/install")
			return Object.keys(body).length ? fail(400) : this.issue(req);
		const audio = new URL(req.url).pathname === "/audio";
		if (Object.keys(body).length !== 1) return fail(400);
		const q =
			typeof body.query === "string"
				? body.query.trim().replace(/\s+/g, " ")
				: "";
		const uploads = new URL(req.url).pathname === "/uploads";
		if (uploads) {
			const u = body.uploads;
			if (
				!u ||
				typeof u !== "object" ||
				Object.keys(u).length !== 2 ||
				typeof u.channel !== "string" ||
				!/^UC[\w-]{22}$/.test(u.channel) ||
				typeof u.page !== "string" ||
				!/^[\w=-]{0,192}$/.test(u.page)
			)
				return fail(400);
		} else if (audio) {
			if (
				!Array.isArray(body.ids) ||
				!body.ids.length ||
				body.ids.length > 50 ||
				body.ids.some(
					(id) => typeof id !== "string" || !/^[a-zA-Z0-9_-]{11}$/.test(id),
				) ||
				new Set(body.ids).size !== body.ids.length
			)
				return fail(400);
		} else if (!/^[\p{L}\p{M}\p{N} .,'-]{2,64}$/u.test(q)) return fail(400);
		const token = req.headers
			.get("authorization")
			?.match(/^Bearer ([a-f0-9]{64})$/)?.[1];
		if (!token) return fail(401);
		const client = await digest(token);
		if (this.env.REVOKED?.split(",").includes(client)) return fail(403);
		const registry = await this.ctx.storage.get<Registry>("registry");
		if ((registry?.tokens[client] ?? 0) <= Date.now()) return fail(401);
		if (uploads && body.uploads)
			return this.uploads(body.uploads.channel, body.uploads.page, client);
		if (audio && body.ids) return this.audio(body.ids, client);
		const key = await digest(q.toLowerCase());
		const global = Number(this.env.GLOBAL_LIMIT ?? 90),
			individual = Number(this.env.INSTALL_LIMIT ?? 10);
		if (
			!Number.isInteger(global) ||
			global < 1 ||
			global > 100 ||
			!Number.isInteger(individual) ||
			individual < 1 ||
			individual > 20
		)
			return fail(503);
		// One small-group object serializes cache misses through upstream completion.
		// The request deadline stays below the Durable Object concurrency gate timeout.
		return this.ctx.blockConcurrencyWhile(async () => {
			const today = day(new Date());
			let data = await this.ctx.storage.get<Ledger>("budget-v2");
			if (!data || data.day !== today)
				data = {
					day: today,
					total: 0,
					clients: {},
					last: {},
					blockedUntil: 0,
					failures: 0,
				};
			const remaining = () =>
				Math.max(
					0,
					Math.min(
						global - data.total,
						individual - (data.clients[client] ?? 0),
					),
				);
			const cached = await this.ctx.storage.get<{
				day: string;
				videos: Video[];
			}>(`result:${key}`);
			if (cached?.day === today)
				return Response.json({ videos: cached.videos, remaining: remaining() });
			if (
				!remaining() ||
				data.blockedUntil > Date.now() ||
				Date.now() - (data.last[client] ?? 0) < 3000
			)
				return fail(429);
			data.total++;
			data.clients[client] = (data.clients[client] ?? 0) + 1;
			data.last[client] = Date.now();
			await this.ctx.storage.put("budget-v2", data);
			const url = new URL("https://www.googleapis.com/youtube/v3/search");
			url.search = new URLSearchParams({
				part: "snippet",
				type: "video",
				maxResults: "25",
				q,
				fields: "items(id/videoId,snippet(title,channelTitle))",
			}).toString();
			try {
				const upstream = await fetch(url, {
					headers: { "X-Goog-Api-Key": this.env.YOUTUBE_KEY },
					signal: AbortSignal.timeout(6000),
					redirect: "manual",
				});
				if (upstream.status === 429 || upstream.status === 403) {
					data.blockedUntil = Date.now() + 3600000;
					await this.ctx.storage.put("budget-v2", data);
					return fail(429);
				}
				if (!upstream.ok) throw Error("upstream");
				const result = (await upstream.json()) as {
					items: {
						id: { videoId: string };
						snippet: { title: string; channelTitle: string };
					}[];
				};
				const videos = result.items
					.slice(0, 25)
					.map((i) => ({
						id: i.id.videoId,
						title: i.snippet.title,
						creator: i.snippet.channelTitle,
					}))
					.filter(
						(v) =>
							/^[\w-]{11}$/.test(v.id) &&
							typeof v.title === "string" &&
							typeof v.creator === "string",
					);
				if ((await this.ctx.storage.getAlarm()) === null)
					await this.ctx.storage.setAlarm(Date.now() + 86400000);
				await this.ctx.storage.put(`result:${key}`, { day: today, videos });
				data.failures = 0;
				await this.ctx.storage.put("budget-v2", data);
				return Response.json({ videos, remaining: remaining() });
			} catch {
				data.failures = Math.min(8, data.failures + 1);
				data.blockedUntil = Date.now() + 1000 * 2 ** data.failures;
				await this.ctx.storage.put("budget-v2", data);
				return fail(502);
			}
		});
	}
}
