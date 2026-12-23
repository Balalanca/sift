// A synthetic in-memory adapter for the development preview. Never ship this in the extension.
const feed = [
	[
		"A field guide to the architecture of old railway stations",
		"Field Notes",
		"Adjacent to urban design",
		832,
	],
	["Throwing a narrow-necked vase", "Clay Works", "Explore a new subject", 535],
	[
		"How tides shape a coral reef",
		"Shallow Water",
		"Revisit marine biology",
		645,
	],
	[
		"The sound of a handmade guitar",
		"Studio North",
		"Connects music and design",
		908,
	],
	[
		"An edible garden on a city roof",
		"Green Blocks",
		"Related to gardens",
		723,
	],
	[
		"The changing colours of ceramic glazes",
		"Open Kiln",
		"Related to ceramics",
		592,
	],
].map(([title, creator, reason, seconds], i) => ({
	id: String(i),
	title,
	creator,
	reason: `${reason} • New creator`,
	seconds,
}));
const interests = [
	"Design",
	"Cities",
	"Gardens",
	"Ceramics",
	"Clay",
	"Glazes",
	"Guitar",
	"Jazz",
	"Reefs",
	"Tides",
	"Plankton",
	"History",
].map((label, i) => ({
	label,
	strength: 1 + (i % 5),
	support: i + 1,
	state: i % 4 ? (i % 3 ? "Established" : "Emerging") : "Dormant",
	community: Math.floor(i / 3),
	links: i % 3 === 0 ? [i + 1, i + 2] : [],
	months: { "2026-03": 2, "2026-04": 4, "2026-05": i + 1 },
}));
let state = {
	stats: { events: 50, videos: 38, creators: 16 },
	settings: {
		exploration: 70,
		shorts: false,
		languages: "",
		suppress: "",
		thumbnails: true,
	},
	feed: feed.slice(0, 3),
	interests,
	languages: { en: 50 },
	saved: [],
	blocks: [],
	remaining: 8,
	gateway: true,
	graph: true,
	catalogue: 6,
	total: 38,
	sample: 38,
	version: "MiniLM-int8 · Sample",
	ratings: {},
	outcomes: [],
};
let start = 0;
const prior = [];
export async function call(path, body = {}) {
	switch (path) {
		case "state":
			return structuredClone(state);
		case "settings":
			state.settings = body;
			return {};
		case "refresh":
			start = start ? 0 : 3;
			state.feed = feed
				.slice(start, start + 3)
				.filter((v) => !state.blocks.some((b) => b.creator === v.creator));
			return { added: state.feed.length };
		case "action": {
			if (body.kind === "undo") {
				if (!prior.length) return { changed: false };
				state = prior.pop();
				return { changed: true };
			}
			prior.push(structuredClone(state));
			const item = feed.find((v) => v.id === body.id);
			if (body.kind === "save") state.saved.unshift(item);
			if (["remove", "watched"].includes(body.kind))
				state.saved = state.saved.filter((v) => v.id !== body.id);
			if (["block", "reject", "watched"].includes(body.kind))
				state.feed = state.feed.filter((v) => v.id !== body.id);
			if (body.kind === "block") state.blocks.push(item);
			if (body.kind === "unblock")
				state.blocks = state.blocks.filter((v) => v.id !== body.id);
			return { changed: true };
		}
		case "concepts":
			return { terms: ["Porcelain", "Stoneware", "Glazes"] };
		case "evaluate":
			return { message: "Replay requires the installed engine." };
		default:
			throw Error("Unavailable in this offline sample.");
	}
}
