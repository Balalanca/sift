import { call } from "./api";
import { atlas, type Topic } from "./atlas";
import { ideas } from "./ideas";

type Video = {
	id: string;
	title: string;
	creator: string;
	reason?: string;
	seconds?: number;
	status?: string;
	checked?: string;
	source?: string;
	story?: string;
	latest?: number;
	returning_pick?: number;
};
type State = {
	engine_version?: string;
	graph: boolean;
	last_actions: (Video & { kind: string; created: string })[];
	outcomes: { kind: string; total: number }[];
	gateway: boolean;
	ratings: { worth?: number; reject?: number };
	metrics: {
		impressions: number;
		distinct_picks: number;
		creators: number;
		batches: number;
	};
	feed: Video[];
	saved: Video[];
	blocks: Video[];
	interests: Topic[];
	stats: {
		events: number;
		videos: number;
		creators: number;
		first?: string;
		last?: string;
		repeated: number;
		top_creator_share: number;
	};
	settings: {
		exploration: number;
		shorts: boolean;
		thumbnails?: boolean;
		languages: string;
		suppress: string;
		aliases?: Record<string, string>;
	};
	languages: Record<string, number>;
	version: string;
	built?: string;
	training?: {
		encoder: string;
		cluster_threshold: number;
		max_titles: number;
		import_id: number | null;
		catalogue_size: number;
	};
	remaining: number;
	cooldown?: number;
	catalogue: number;
	sample: number;
	total: number;
};
const main = document.querySelector("main") as HTMLElement;
const notice = document.querySelector("#notice") as HTMLElement;
const connection = document.querySelector("#connection") as HTMLElement;
const tabs = document.querySelectorAll<HTMLButtonElement>("nav button");
let page = location.search === "?import" ? "Settings" : "Discover";
const full = location.search === "?studio";
const expand = element("a", "Full view ↗", "expand");
expand.target = "_blank";
expand.rel = "noreferrer";
if (full) {
	document.body.classList.add("studio");
	const start = Array.from(tabs).find(
		(t) => t.textContent === location.hash.slice(1),
	);
	if (start?.textContent) page = start.textContent;
} else if (location.protocol === "chrome-extension:" && !location.search)
	connection.before(expand);
let state: State;
let busy = false;
let exhausted = false;
let savedQuery = "";
let savedLimit = 20;
function element<K extends keyof HTMLElementTagNameMap>(
	tag: K,
	text = "",
	style = "",
) {
	const node = document.createElement(tag);
	node.textContent = text;
	node.className = style;
	return node;
}
function button(text: string, click: () => void, style = "") {
	const b = element("button", text, style);
	b.onclick = click;
	return b;
}
async function run(task: () => Promise<string>, undo?: () => void) {
	if (busy) return;
	busy = true;
	notice.textContent = "Working…";
	main.inert = true;
	try {
		const result = await task();
		state = await call("state");
		retryAt = Date.now() + (state.cooldown ?? 0) * 1000;
		connection.textContent = "●  Local engine";
		notice.textContent = result;
		if (undo && result === "Updated locally")
			notice.append(button("Undo", undo));
		render();
	} catch (error) {
		if (error instanceof TypeError) {
			connection.textContent = "○  Offline";
			notice.textContent = "Start the Sift local engine to reconnect.";
			notice.append(button("Retry", init));
		} else notice.textContent = String(error);
	} finally {
		busy = false;
		main.inert = false;
	}
}
function action(v: Video, kind: string, expected?: string) {
	void run(
		async () => {
			const result = await call<{ changed: boolean }>("action", {
				expected,
				id: v.id,
				title: v.title,
				creator: v.creator,
				source: "popup",
				kind,
			});
			if (result?.changed === false) return "Already applied or superseded";
			return kind === "undo" ? "Undone" : "Updated locally";
		},
		kind === "undo" || kind === "unblock"
			? undefined
			: () => action(v, "undo", kind),
	);
}
// The model can produce a high similarity for an ambiguous title. Only
// name a topic when the card itself provides supporting words.
function evidence(v: Video) {
	const phrase = (s: string) =>
		s
			.toLowerCase()
			.match(/[\p{L}\p{M}\p{N}]+/gu)
			?.join(" ") ?? "";
	const title = ` ${phrase(v.title)} `;
	const ignored = new Set([
		"other",
		"this",
		"that",
		"with",
		"from",
		"your",
		"what",
		"have",
		"when",
		"into",
		"about",
		"video",
		"official",
		"oficial",
		"views",
		"game",
		"games",
		"music",
		"time",
		"like",
		"more",
		"best",
		"just",
		"world",
		"first",
		"youtube",
		"shorts",
		"will",
		"most",
		"these",
		"they",
		"their",
		"which",
		"where",
		"there",
		"only",
		"than",
		"never",
		"every",
	]);
	const hits = new Set<string>();
	for (const t of state.interests ?? []) {
		if (t.support < 2 || t.state === "Provisional") continue;
		for (const term of t.label.toLowerCase().split(" · ")) {
			const key = phrase(term);
			if (key.length >= 4 && !ignored.has(key) && title.includes(` ${key} `))
				hits.add(term);
		}
	}
	return [...hits];
}
function why(v: Video) {
	if (v.source === "starter") return "Starter collection";
	if (!v.reason) return "Saved for later";
	if (v.reason.startsWith("Explore")) return v.reason;
	if (v.reason.startsWith("Related to your feedback")) return v.reason;
	const matched = evidence(v);
	const creator = v.reason.split(" • ")[1];
	const text = matched.length
		? `Matches your interests in ${matched.slice(0, 2).join(" and ")}`
		: v.reason.startsWith("Explore")
			? "Explore a new subject"
			: "Suggested by title similarity";
	return creator ? `${text} · ${creator}` : text;
}
function card(v: Video) {
	const item = element("article");
	item.setAttribute("aria-label", v.title);
	const a = element("a", "", "video");
	a.href = `https://www.youtube.com/watch?v=${v.id}`;
	a.target = "_blank";
	a.rel = "noreferrer";
	const img = element("img");
	img.alt = "";
	img.width = 128;
	img.height = 72;
	img.loading = "lazy";
	img.referrerPolicy = "no-referrer";
	const label = element("div", v.title);
	label.append(
		element(
			"small",
			v.creator +
				(v.seconds
					? " · " +
						Math.floor(v.seconds / 60) +
						":" +
						String(v.seconds % 60).padStart(2, "0")
					: ""),
		),
	);
	if (state.settings.thumbnails !== false) {
		const cover = element(
			"span",
			v.creator.trim().slice(0, 1).toUpperCase(),
			"cover",
		);
		cover.setAttribute("aria-hidden", "true");
		img.onerror = () => img.remove();
		img.src = `https://i.ytimg.com/vi/${v.id}/mqdefault.jpg`;
		cover.append(img);
		a.append(cover);
	} else a.classList.add("text-only");
	a.append(label);
	const row = element("div", "", "row");
	const saved = state.saved.some((s) => s.id === v.id);
	const menu = element("select");
	menu.ariaLabel = "Other feedback";
	for (const [key, name] of [
		["", "More"],
		["more", "More like this"],
		["less", "Less like this"],
		["watched", "Watched"],
		["block", "Block creator"],
		["undo", "Undo"],
	])
		menu.add(new Option(name, key));

	menu.onchange = () => {
		if (menu.value) action(v, menu.value);
		menu.selectedIndex = 0;
	};
	row.append(
		button("Worth it", () => action(v, "worth"), "primary"),
		button("Not for me", () => action(v, "reject")),
		button(saved ? "Remove" : "Save", () =>
			action(v, saved ? "remove" : "save"),
		),
		menu,
	);
	item.append(
		a,
		element("p", (v.returning_pick ? "Shown earlier · " : "") + why(v)),
	);
	if (v.status)
		item.append(
			element(
				"small",
				`${v.status === "available" ? "Embed available" : "Embed unavailable · playback may still work"} · ${v.checked?.slice(0, 10)}`,
			),
		);
	if (v.story && /^\d+$/.test(v.story)) {
		const source = element("a", "Source ↗");
		source.ariaLabel = "Community submission (opens a new tab)";
		source.href = `https://news.ycombinator.com/item?id=${v.story}`;
		source.rel = "noreferrer";
		source.target = "_blank";
		item.querySelector("p")?.append(source);
	}
	item.append(row);
	return item;
}
function slider(defer = false, target = main) {
	const name = element("label", "Exploration");
	const value = element("strong", `${state.settings.exploration}%`);

	const input = element("input");
	input.type = "range";
	input.id = "intensity";
	name.htmlFor = input.id;
	input.value = String(state.settings.exploration);
	const mix = element("small", "", "mix");
	const explain = () => {
		const n = Math.round((Number(input.value) * 15) / 100);
		mix.textContent =
			n + " unexplored · " + (15 - n) + " familiar picks on refresh";
		input.setAttribute("aria-valuetext", input.value + "%, " + mix.textContent);
	};
	explain();
	input.oninput = () => {
		explain();
		value.textContent = `${input.value}%`;
	};
	if (!defer)
		input.onchange = () =>
			run(async () => {
				await call("settings", {
					...state.settings,
					exploration: Number(input.value),
				});
				return "Applies to your next refresh.";
			});
	const scale = element("div", "", "scale");
	scale.append(name, input, value);
	target.append(scale, mix);
	return input;
}
function importer() {
	const section = element("section");
	const link = element("a", "Open Google Takeout ↗");
	link.href = "https://takeout.google.com/";
	link.target = "_blank";
	link.rel = "noreferrer";
	const file = element("input");
	file.type = "file";
	file.accept = ".json,.zip";
	file.ariaLabel = "Watch history JSON or Takeout ZIP";
	file.onchange = () => {
		const selected = file.files?.[0];
		if (!selected) return;
		void run(async () => {
			const form = new FormData();
			form.append("file", selected);
			const timer = setInterval(
				() =>
					call<{ stage: string }>("progress")
						.then((p) => {
							if (p.stage !== "Idle") notice.textContent = p.stage;
						})
						.catch(() => {}),
				800,
			);
			try {
				const r = await call<{
					added: number;
					duplicates: number;
					skipped: number;
				}>("import", form);
				page = "Discover";
				return (
					r.added +
					" new views · " +
					r.duplicates +
					" duplicates · " +
					r.skipped +
					" skipped"
				);
			} finally {
				clearInterval(timer);
			}
		});
	};
	section.append(
		element("h2", "Import watch history"),
		link,
		element(
			"p",
			"Deselect all, then select YouTube and YouTube Music. Choose history only and set its format to JSON. Import the ZIP or watch-history.json here.",
		),
		file,
		element(
			"small",
			"Keep this window open during import. Reimports skip duplicates.",
		),
	);
	if (location.protocol === "chrome-extension:" && !location.search) {
		const tab = element("a", "Open import in a separate tab ↗");
		tab.target = "_blank";
		tab.href = "popup.html?import";
		tab.rel = "noopener";
		section.append(tab);
	}
	main.append(section);
}
function link(label: string, url: string) {
	const a = element("a", label);
	a.href = url;
	a.target = "_blank";
	a.rel = "noreferrer";
	return a;
}
function youtube(target: HTMLElement = main) {
	const panel = element("details", "", "youtube");
	panel.append(element("summary", "Search YouTube"));
	const standalone = location.search === "?youtube";
	panel.open = standalone;
	if (!standalone)
		panel.append(
			link("Keep search open in a separate tab ↗", "popup.html?youtube"),
		);
	const form = element("form");
	const source = link("", "https://www.youtube.com/");
	const logo = element("img");
	logo.src = "youtube.png";
	logo.alt = "YouTube";
	logo.height = 20;
	source.append(logo);
	const intro = element("div", "", "row");
	intro.append(
		source,
		element(
			"small",
			"Up to 3 new searches per installation and 10 shared each day. Resets at midnight Pacific.",
		),
	);
	const input = element("input");
	input.type = "text";
	input.autocomplete = "off";
	input.ariaLabel = "Public YouTube topic";
	input.placeholder = "Enter a public topic";
	input.maxLength = 64;
	input.required = true;
	const consent = element("input");
	consent.type = "checkbox";
	consent.required = true;
	const label = element("label");
	label.append(
		consent,
		" I accept ",
		link("YouTube’s Terms of Service", "https://www.youtube.com/t/terms"),
		" and the ",
		link("Sift privacy policy", "privacy.html"),
		".",
	);
	const send = element("button", "Search YouTube", "primary");
	send.type = "submit";
	const status = element("p");
	status.setAttribute("role", "status");
	const results = element("ol");
	results.ariaLabel = "YouTube results";
	const suggestions = element("div", "", "suggestions");
	let round = 0;
	const suggest = button("Get ideas offline", async () => {
		suggest.disabled = true;
		try {
			const local = ideas(state.interests ?? [], round++);
			if (state.graph) {
				const { terms } = await call<{ terms: string[] }>("concepts", {
					topic: input.value.trim(),
				});
				const start = terms.length ? ((round - 1) * 3) % terms.length : 0;
				for (const topic of [
					...terms.slice(start),
					...terms.slice(0, start),
				].slice(0, 3))
					local.push({
						topic,
						reason: input.value.trim() ? "Related word" : "Random topic",
					});
			}
			suggestions.replaceChildren(
				element(
					"small",
					local.length
						? "Choose a draft, then review it. Only the topic you submit leaves this computer."
						: "No ideas yet. Try a short noun or import a history.",
				),
			);
			for (const idea of local) {
				const draft = button(`${idea.reason} · ${idea.topic}`, () => {
					input.value = idea.topic;
					consent.checked = false;
					input.focus();
				});
				draft.type = "button";
				suggestions.append(draft);
			}
			suggest.textContent = "More offline ideas";
		} catch {
			suggestions.textContent =
				"Offline suggestions unavailable. You can still type a topic.";
		} finally {
			suggest.disabled = false;
		}
	});
	suggest.type = "button";
	suggest.hidden = !state.graph && !ideas(state.interests ?? [], 0).length;
	form.append(
		intro,
		input,
		suggest,
		suggestions,
		element(
			"p",
			"Sift sends this topic and an installation token through Cloudflare to search via YouTube API Services. Google receives the topic. Cached results may be shared.",
		),
		label,
		send,
		status,
	);
	form.onsubmit = async (event) => {
		event.preventDefault();
		if (busy || !consent.checked) return;
		const topic = input.value.trim();
		if (!/^[\p{L}\p{M}\p{N} .,'-]{2,64}$/u.test(topic)) {
			status.textContent =
				"Use 2–64 letters, numbers, spaces, periods, commas, apostrophes or hyphens.";
			input.focus();
			return;
		}
		busy = true;
		send.disabled = true;
		status.textContent = "Searching YouTube…";
		try {
			const r = await call<{ videos: Video[]; remaining: number }>("youtube", {
				topic,
				consent: true,
			});
			results.replaceChildren();
			for (const video of r.videos) {
				const item = element("li");
				item.append(
					link(video.title, `https://www.youtube.com/watch?v=${video.id}`),
					element("small", video.creator),
				);
				results.append(item);
			}
			const count = r.videos.length;
			status.textContent = `${count || "No"} ${count === 1 ? "result" : "results"} for “${topic}” · ${r.remaining} new ${r.remaining === 1 ? "search" : "searches"} left today. Cached searches are free.`;
		} catch (error) {
			status.textContent =
				(error instanceof TypeError
					? "Start Sift to reconnect."
					: error instanceof Error
						? error.message
						: "Search unavailable.") +
				(results.childElementCount ? " Showing previous results." : "");
		} finally {
			busy = false;
			send.disabled = false;
		}
	};
	panel.append(form, results);
	target.append(panel);
}
function discovery() {
	const tools = element("div", "", "sources");
	main.append(tools);
	if (state.gateway) youtube(tools);
	const details = element("details");
	details.open = exhausted && !state.interests.length && state.remaining > 0;
	details.append(element("summary", "Find more videos online"));
	const topic = element("input");
	topic.type = "text";
	topic.placeholder = "Optional topic or leave blank for a surprise";
	topic.ariaLabel = "Topic to share with public search";
	topic.maxLength = 64;
	const graph = element("input");
	graph.type = "checkbox";
	const check = element("label");
	check.append(graph, " Explore related topics via Wikipedia and Wikidata");
	const related = element("div", "", "suggestions");
	for (const interest of state.interests.slice(0, 6)) {
		const word = interest.label.split(" · ")[0].slice(0, 64);
		related.append(
			button(word, () => {
				topic.value = word;
				topic.focus();
			}),
		);
	}
	details.append(
		element(
			"p",
			"Public search sends the topic you choose to the Hacker News index and checks video links with YouTube. Related search also shares the topic with Wikimedia. Your profile stays local.",
		),
		topic,
		related,
		check,
	);
	if (state.graph) {
		const options = element("div", "", "suggestions");
		const suggest = button("Suggest topics offline", async () => {
			suggest.disabled = true;
			try {
				const { terms } = await call<{ terms: string[] }>("concepts", {
					topic: topic.value.trim(),
				});
				options.replaceChildren(
					...terms.map((t) =>
						button(t, () => {
							topic.value = t;
							topic.focus();
						}),
					),
				);
				if (!terms.length)
					options.textContent = "Try an English noun or leave the field blank.";
			} catch (e) {
				options.textContent = String(e);
			} finally {
				suggest.disabled = false;
			}
		});
		details.append(suggest, options);
	}
	const submit = button(
		"Search public links",
		() =>
			run(async () => {
				const timer = setInterval(
					() =>
						call<{ stage: string }>("progress")
							.then((p) => {
								if (busy && p.stage !== "Idle") notice.textContent = p.stage;
							})
							.catch(() => {}),
					800,
				);
				try {
					const r = await call<{
						added: number;
						local?: boolean;
						found: number;
						issues: string[];
						related: string[];
					}>("discover", { topic: topic.value.trim(), graph: graph.checked });
					exhausted = !r.added;
					if (r.local)
						return `Used ${r.added} local picks. No online requests sent.`;
					const notes = [
						r.added
							? `${r.added} picks · ${r.found} new catalogue entries`
							: "No fresh matches. Kept the previous selection.",
					];
					if (r.issues.length)
						notes.push(`Unavailable · ${r.issues.join(", ")}`);
					if (r.related.length)
						notes.push(`Related · ${r.related.slice(0, 3).join(", ")}`);
					return notes.join(" · ");
				} finally {
					clearInterval(timer);
				}
			}),
		"primary",
	);
	submit.disabled = state.remaining === 0;
	details.append(
		submit,
		element(
			"small",
			`  ${state.remaining} online ${state.remaining === 1 ? "lookup" : "lookups"} left today (UTC)`,
		),
	);
	tools.append(details);
	for (const child of tools.querySelectorAll("details")) {
		child.ontoggle = () => {
			if (!child.open) return;
			for (const other of tools.querySelectorAll("details"))
				if (other !== child) other.open = false;
		};
	}
}
function settings() {
	main.append(
		element("h1", "Settings"),
		element(
			"p",
			state.stats.events +
				" views · " +
				state.stats.videos +
				" videos · " +
				state.stats.creators +
				" creators",
		),
		element(
			"small",
			`Model ${state.version || "not built"} · English titles only`,
		),
	);
	const stats = state.stats;
	if (state.training && state.built) {
		const model = element("details");
		model.append(
			element("summary", "Model details"),
			element(
				"p",
				`Built ${state.built.slice(0, 10)} UTC · ${state.training.import_id ? `Import ${state.training.import_id}` : "No import"} · ${state.training.catalogue_size} catalogue entries at build time`,
			),
			element(
				"p",
				`Encoder ${state.training.encoder.slice(0, 12)} · Similarity threshold ${state.training.cluster_threshold} · Up to ${state.training.max_titles.toLocaleString()} history titles`,
			),
			element(
				"small",
				"Ratings guide ranking. Rebuild to update topic recency from your import.",
			),
		);
		main.append(model);
	}
	if (stats.first)
		main.append(
			element(
				"p",
				`${stats.first.slice(0, 10)} – ${stats.last?.slice(0, 10)} · ${stats.repeated} repeated videos · Top creator ${Math.round(stats.top_creator_share * 100)}% of views`,
			),
		);
	const reports = element("section", "", "report");
	const output = element("p");
	output.setAttribute("role", "status");
	const percent = (x: number) => `${Math.round(x * 1000) / 10}%`;
	const replay = button("Run local replay", async () => {
		replay.disabled = true;
		output.textContent = "Comparing earlier views with later discoveries…";
		try {
			const r = await call<{
				message?: string;
				matched: number;
				held: number;
				size: number;
				cut: string;
				expected: number;
				single: number;
				multiple: number;
			}>("evaluate");
			output.textContent =
				(r.held
					? `Since ${r.cut}, ${r.matched} of ${r.held} new views matched the ${r.size} candidates tested. `
					: "") +
				(r.message ||
					`Recall at 15 among matches · Random ${percent(r.expected)} · Single interest ${percent(r.single)} · Multiple interests ${percent(r.multiple)}`);
		} catch (e) {
			output.textContent = String(e);
		} finally {
			replay.disabled = false;
		}
	});
	const rated = (kind: string) =>
		state.outcomes?.find((x) => x.kind === kind)?.total || 0;
	reports.append(
		element("h2", "Discovery outcomes"),
		element(
			"p",
			`${rated("worth")} worth watching · ${rated("reject")} rejected after recommendation`,
		),
		element(
			"small",
			"Replay uses the first 80% of your history and today’s catalogue. A view is only a weak signal of interest.",
		),
		replay,
		output,
	);
	main.append(reports);
	if (state.last_actions?.length) {
		const history = element("details");
		history.append(element("summary", "Recent feedback"));
		for (const v of state.last_actions) {
			const entry = element(
				"p",
				`${v.created.slice(0, 10)} · ${v.kind} · ${v.title} `,
			);
			entry.append(button("Undo", () => action(v, "undo", v.kind)));
			history.append(entry);
		}
		main.append(history);
	}
	importer();
	const catalogue = element("section");
	const upload = element("input");
	upload.type = "file";
	upload.accept = ".json";
	upload.ariaLabel = "Independent video catalogue";
	upload.onchange = () => {
		const file = upload.files?.[0];
		if (!file) return;
		void run(async () => {
			if (file.size > 3900000)
				throw Error("Choose a catalogue smaller than 3.9 MB.");
			let rows: unknown;
			try {
				rows = JSON.parse(await file.text());
			} catch {
				throw Error("Choose a valid JSON list of videos.");
			}
			if (!Array.isArray(rows) || !rows.length || rows.length > 5000)
				throw Error("Choose a list of 1–5,000 videos.");
			const { added } = await call<{ added: number }>("catalogue", rows);
			if (!added) return "All these videos are already in your catalogue.";
			exhausted = false;
			return `Added ${added} of ${rows.length} videos. Refresh Discover to use them.`;
		});
	};
	catalogue.append(
		element("h2", "Expand your catalogue"),
		element(
			"p",
			"Choose a JSON list of independently described videos with id, title and creator.",
		),
		upload,
	);
	main.append(
		catalogue,
		element(
			"p",
			`${state.sample} of ${state.total} distinct English history titles modelled · ${state.catalogue} catalogue entries`,
		),
	);
	const preferences = element("section", "", "preferences");
	reports.before(preferences);
	preferences.append(element("h2", "Discovery preferences"));
	const intensity = slider(true, preferences);
	const s = state.settings;
	const shorts = element("input");
	shorts.type = "checkbox";
	shorts.checked = s.shorts;
	const check = element("label");
	check.append(shorts, " Include short videos");
	const thumbnails = element("input");
	thumbnails.type = "checkbox";
	thumbnails.checked = s.thumbnails !== false;
	const pictures = element("label");
	pictures.append(thumbnails, " Load thumbnails from YouTube");
	preferences.append(
		check,
		pictures,
		element(
			"small",
			"Turn off thumbnails to browse local picks without contacting YouTube.",
		),
	);
	function field(name: string, value: string) {
		const label = element("label", name);
		const input = element("input");
		input.type = "text";
		input.value = value;
		label.append(input);
		preferences.append(label);
		return input;
	}
	preferences.append(
		element(
			"small",
			"Only English titles are used for learning and recommendations. Your full import stays on this device.",
		),
	);
	const suppress = field("Hide title phrases, separated by commas", s.suppress);
	preferences.append(
		button(
			"Save preferences",
			() =>
				run(async () => {
					await call("settings", {
						...s,
						shorts: shorts.checked,
						thumbnails: thumbnails.checked,
						exploration: Number(intensity.value),
						languages: "en",
						suppress: suppress.value,
					});
					return "Preferences saved";
				}),
			"primary",
		),
	);
	for (const v of state.blocks)
		main.append(button(`Unblock ${v.creator}`, () => action(v, "unblock")));
	const controls = element("section", "", "data-controls");
	if (state.metrics) {
		const m = state.metrics;
		const report = element("section");
		report.append(
			element("h2", "Discovery so far"),
			element(
				"p",
				`${m.distinct_picks} different picks · ${m.creators} creators · ${m.batches} batches`,
			),
			element(
				"p",
				`${state.ratings.worth ?? 0} worth it · ${state.ratings.reject ?? 0} not for me · ${m.impressions - m.distinct_picks} repeat picks`,
			),
		);
		main.append(report);
	}
	controls.append(
		element("h2", "Local data"),
		element(
			"p",
			`Sift ${state.engine_version ?? "preview"} · Community search available on request. YouTube Data API gateway ${state.gateway ? "configured" : "disconnected"}.`,
		),
		button("Rebuild", () =>
			run(async () => {
				await call("rebuild");
				return "Rebuilt";
			}),
		),
		button("Export", () =>
			run(async () => {
				const a = element("a");
				a.href = URL.createObjectURL(
					new Blob([JSON.stringify(await call("export"))], {
						type: "application/json",
					}),
				);
				a.download = "sift-export.json";
				a.click();
				setTimeout(() => URL.revokeObjectURL(a.href), 30000);
				return "Private export prepared";
			}),
		),
		button(
			"Delete data",
			() => {
				if (
					confirm(
						"Delete all local Sift history, preferences, ratings and saved videos?",
					)
				)
					void run(async () => {
						await call("delete");
						page = "Discover";
						exhausted = false;
						savedQuery = "";
						savedLimit = 20;
						return "Local data deleted";
					});
			},
			"danger",
		),
	);
	main.append(controls);
}
function watchlist() {
	const head = element("div", "", "row");
	head.append(
		element("h1", "Watchlist"),
		element("small", `${state.saved.length} saved`),
	);
	main.append(head);
	if (!state.saved.length) {
		savedQuery = "";
		savedLimit = 20;
		const empty = element("section", "", "hero");
		empty.append(
			element("h2", "Your next watch starts here"),
			element(
				"p",
				"Save a discovery to keep it here. Your list stays on this computer.",
			),
			button("Browse discoveries", () => tabs[0].click(), "primary"),
		);
		main.append(empty);
		return;
	}
	const filter = element("input");
	filter.type = "search";
	filter.ariaLabel = "Filter saved videos";
	filter.placeholder = "Search titles or creators";
	filter.value = savedQuery;
	const count = element("small", "", "count");
	count.role = "status";
	const list = element("div");
	const more = button("Show 20 more", () => {
		savedLimit += 20;
		draw();
	});
	function draw() {
		const query = savedQuery.trim().toLowerCase();
		const matches = state.saved.filter(
			(v) =>
				!query ||
				v.title.toLowerCase().includes(query) ||
				v.creator.toLowerCase().includes(query),
		);
		const visible = matches.slice(0, savedLimit);
		list.replaceChildren(...visible.map(card));
		count.textContent = matches.length
			? `Showing ${visible.length} of ${matches.length}`
			: "No matches. Try a different title or creator.";
		more.hidden = matches.length <= visible.length;
	}
	filter.oninput = () => {
		savedQuery = filter.value;
		savedLimit = 20;
		draw();
	};
	const check = element("details");
	check.append(
		element("summary", "Check availability"),
		element(
			"p",
			"Send up to 10 saved video IDs to YouTube to check embed availability. Results last seven days.",
		),
		button("Check now", () =>
			run(async () => {
				const result = await call<{ checked: number; issues?: string[] }>(
					"check",
				);
				return result.issues?.length
					? "YouTube unavailable. Saved videos kept."
					: result.checked
						? `${result.checked} checked`
						: "No more checks due.";
			}),
		),
	);
	main.append(filter, check, count, list, more);
	draw();
}
let retryAt = 0;
function personalRefresh(row: HTMLElement, local: HTMLButtonElement) {
	local.textContent = "Refresh picks";
	local.title =
		"Show another selection from this device. Unseen videos come first.";
	row.append(local);
	const options = element("div", "", "row refill-options");
	const status = element("small");
	options.append(status);
	main.append(row, options);
	if (!state.remaining) {
		const reset = new Date();
		reset.setUTCHours(24, 0, 0, 0);
		const when = reset.toLocaleTimeString("en", {
			hour: "numeric",
			minute: "2-digit",
		});
		status.textContent = `Local rotation available. Online refills resume at ${when}.`;
		const update = () => {
			if (!row.isConnected) return;
			if (Date.now() >= reset.getTime()) {
				status.textContent = "Online refills may be available.";
				options.append(button("Check availability", init));
			} else setTimeout(update, Math.min(60000, reset.getTime() - Date.now()));
		};
		update();
		return;
	}
	const find = button(
		"Find fresh picks",
		() =>
			run(async () => {
				notice.textContent = "Checking your catalogue…";
				let pending = true;
				const timer = setInterval(() => {
					void call<{ stage: string }>("progress")
						.then((p) => {
							if (pending && p.stage !== "Idle") notice.textContent = p.stage;
						})
						.catch(() => {});
				}, 1000);
				try {
					const result = await call<{
						added: number;
						issues?: string[];
						local?: boolean;
					}>("discover", { personal: true });
					exhausted = !result.added;
					const issue = result.issues
						?.map((x) =>
							x === "YouTube metadata"
								? "YouTube metadata was unavailable"
								: x === "HN index"
									? "The public index was unavailable"
									: x,
						)
						.join(", ");
					if (!result.added)
						return `${
							issue ? `Refresh incomplete. ${issue}.` : "No new matches found."
						}${state.feed.length ? " Kept your existing picks." : " Try a public topic below."}`;
					return (
						result.added +
						(result.added === 1 ? " new pick" : " new picks") +
						" at the top." +
						(issue ? ` Some checks failed (${issue}).` : "")
					);
				} finally {
					pending = false;
					clearInterval(timer);
				}
			}),
		"primary",
	);
	find.className = "";
	options.append(find);
	main.append(
		element(
			"small",
			"Finding fresh picks may send public video IDs to YouTube.",
		),
	);
	function countdown() {
		const seconds = Math.max(0, Math.ceil((retryAt - Date.now()) / 1000));
		find.disabled = seconds > 0;
		status.textContent = seconds
			? `Ready in ${seconds}s`
			: `${state.remaining} online ${state.remaining === 1 ? "refill" : "refills"} left today (UTC)`;
		if (seconds && find.isConnected) setTimeout(countdown, 1000);
	}
	countdown();
}
function render() {
	main.replaceChildren();
	expand.href = "popup.html?studio#" + page;
	if (full) {
		document.title = page + " · Sift";
		history.replaceState(null, "", "#" + page);
		document.body.dataset.page = page;
	}
	for (const b of tabs) b.ariaCurrent = String(b.textContent === page);
	if (page === "Settings") return settings();
	if (page === "Atlas") {
		const heading = element("div", "", "row");
		heading.append(
			element("h1", "Interest Atlas"),
			button("Reload", () =>
				run(async () => {
					await call("rebuild");
					return "Map rebuilt from local history.";
				}),
			),
		);
		const aliases = state.settings.aliases ?? {};
		main.append(
			heading,
			atlas(state.interests, aliases, (key, name) =>
				run(async () => {
					const next = { ...aliases };
					if (name) next[key] = name;
					else delete next[key];
					await call("settings", { ...state.settings, aliases: next });
					return "Atlas label updated locally.";
				}),
			),
		);
		if (full)
			main.append(
				element(
					"p",
					state.stats.videos.toLocaleString() +
						" videos · " +
						state.stats.creators.toLocaleString() +
						" creators · " +
						state.stats.events.toLocaleString() +
						" recorded views",
					"insights",
				),
			);
		return;
	}
	if (page === "Watchlist") return watchlist();
	if (location.search === "?youtube" && state.gateway) {
		document.querySelector("nav")?.setAttribute("hidden", "");
		document.title = "Search YouTube · Sift";
		document.body.classList.add("search-tab");
		youtube();
		main.append(link("Open local discoveries ↗", "popup.html"));
		return;
	}
	const refresh = button(
		"Refresh",
		() =>
			run(async () => {
				const r = await call<{ added: number; returning?: number }>("refresh");
				const returning = r.returning ?? 0;
				exhausted = !r.added && !returning;
				if (returning)
					return r.added
						? `${r.added} unseen · ${returning} shown earlier`
						: `${returning} earlier ${returning === 1 ? "pick" : "picks"} · No unseen matches left locally.`;
				if (r.added)
					return `${r.added} ${r.added === 1 ? "discovery" : "discoveries"}`;
				if (!state.stats.events)
					return "No more unseen examples. Recent picks rest for 30 days.";
				return (
					"No other picks fit this mix. Previous selection kept. " +
					(state.remaining
						? "Try Find fresh picks."
						: "Online refills resume at midnight UTC.")
				);
			}),
		"primary",
	);
	if (!state.stats.events && !state.feed.length && !state.catalogue) {
		const hero = element("div", "", "hero");
		hero.append(
			element("h1", "Less noise. Better discoveries."),
			element(
				"p",
				"Build your interest map from YouTube history. Your history and ratings stay on this computer.",
			),
			button("Try the starter collection", () => refresh.click(), "primary"),
		);
		main.append(hero);
		discovery();
		importer();
		return;
	}
	const row = element("div", "", "row");
	const personal = state.stats.events > 0 && state.sample > 0;
	const starter = personal && state.feed.every((v) => v.source === "starter");
	row.append(element("h1", personal ? "For you" : "Your selection"));
	if (personal) personalRefresh(row, refresh);
	else {
		row.append(refresh);
		main.append(row);
	}
	slider();
	if (personal && (!starter || !state.feed.length) && state.feed.length < 15)
		main.append(
			element(
				"small",
				state.feed.length +
					" of 15 picks available. Short selections stay separate from earlier picks.",
				"shortfall",
			),
		);
	if (full && state.metrics)
		main.append(
			element(
				"p",
				state.metrics.distinct_picks +
					" distinct picks · " +
					state.metrics.creators +
					" creators · " +
					state.metrics.batches +
					" selections",
				"insights",
			),
		);

	if (!personal && (exhausted || !state.feed.length)) {
		const help = element("section", "", "refill");
		help.append(
			element(
				"h2",
				state.feed.length ? "Keep exploring" : "Ready for a new selection?",
			),
			element(
				"p",
				state.remaining
					? "Find public links below to expand your local picks, or add your own catalogue. YouTube search stays separate."
					: "Add a catalogue or adjust your filters. Public link searches reset at midnight UTC.",
			),
			button("Catalogue and filters", () => {
				page = "Settings";
				render();
				document
					.querySelector<HTMLElement>(
						'[aria-label="Independent video catalogue"]',
					)
					?.focus();
			}),
		);
		main.append(help);
	}
	discovery();
	if (starter && state.feed.length) {
		const sample = element("details");
		sample.append(
			element("summary", `Starter collection · ${state.feed.length} examples`),
			...state.feed.map(card),
		);
		main.append(sample);
		return;
	}

	if (full && personal) {
		const overview = element("section", "", "overview");
		const selection = element("div", "", "selection");
		const controls = element("div", "", "controls");
		const selectors = [".scale", ".mix", ".shortfall", ".sources"];
		for (const node of Array.from(main.children)) {
			if (selectors.some((s) => node.matches(s))) controls.append(node);
			else selection.append(node);
		}
		const label = element("h2", "Next selection");
		controls.prepend(label);
		overview.append(selection, controls);
		main.append(overview);
	}
	const grid = element("div", "", "picks");
	main.append(
		element(
			"small",
			`${state.feed.length} ${state.feed.length === 1 ? "pick" : "picks"} · Local catalogue`,
			"count",
		),
		grid,
	);
	grid.append(
		...state.feed
			.map((v) => ({
				v,
				priority: v.reason?.startsWith("Related to your feedback")
					? 2
					: v.source === "community" && evidence(v).length
						? 1
						: 0,
			}))
			.sort(
				(a, b) =>
					(a.v.returning_pick ?? 0) - (b.v.returning_pick ?? 0) ||
					(b.v.latest ?? 1) - (a.v.latest ?? 1) ||
					b.priority - a.priority,
			)
			.map(({ v }) => card(v)),
	);
}
for (const tab of tabs)
	tab.onclick = () => {
		if (!busy && state) {
			page = tab.textContent || "Discover";
			notice.replaceChildren();
			render();
			window.scrollTo(0, 0);
		}
	};
function init() {
	void run(async () => "");
}
init();
