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
	liked?: string[];
	metrics: {
		impressions: number;
		distinct_picks: number;
		creators: number;
		batches: number;
	};
	feed: Video[];
	previous?: Video[][];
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
		replenish?: boolean;
		creator_feeds?: boolean;
		older_uploads?: boolean;
		related_feeds?: boolean;
		audio_check?: boolean;
		languages: string;
		suppress: string;
		less_often?: string;
		rarely?: string;
		aliases?: Record<string, string>;
		weights?: Record<string, number>;
		moves?: Record<string, string>;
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
	supply?: string;
	has_inventory?: boolean;
	linked_channels?: number;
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
	const starting = !state;
	if (starting) {
		document.body.classList.add("starting");
		connection.textContent = "";
	}
	notice.textContent = starting ? "" : "Working…";
	main.inert = true;
	try {
		const result = await task();
		state = await call("state");
		retryAt = Date.now() + (state.cooldown ?? 0) * 1000;
		connection.textContent = "●  Ready";
		notice.textContent = result;
		if (undo && result !== "Already applied or superseded")
			notice.append(button("Undo", undo));
		render();
	} catch (error) {
		if (error instanceof TypeError) {
			connection.textContent = "○  Offline";
			notice.textContent = "Start the Sift local engine to reconnect.";
			notice.append(button("Retry", init));
			if (starting) {
				const help = element("section");
				help.append(
					element("h2", "Connect Sift on Windows"),
					element(
						"p",
						"Install the matching Windows app or start Sift.exe from your portable folder. Then select Retry.",
					),
					link(
						"Installation and troubleshooting ↗",
						"https://github.com/Balalanca/sift/blob/main/docs/INSTALLATION.md",
					),
				);
				main.replaceChildren(help);
			}
		} else {
			notice.textContent = String(error);
			if (starting) notice.append(button("Retry", init));
		}
	} finally {
		document.body.classList.remove("starting");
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
			const messages: Record<string, string> = {
				undo: "Undone",
				worth: "Rated For me",
				reject: "Hidden",
				save: "Saved to Watchlist",
				remove: "Removed from Watchlist",
				block: "Channel blocked",
				unblock: "Channel unblocked",
				watched: "Marked as watched",
			};
			return messages[kind] ?? "Feedback saved";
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
	if (v.reason.startsWith("From a channel you watch often"))
		return "Channel you watch often";
	if (v.reason.startsWith("Repeated interest · "))
		return v.reason.slice("Repeated interest · ".length).replace(" • ", " · ");
	if (v.reason.startsWith("Explore a new subject"))
		return v.reason
			.replace("Explore a new subject", "New topic")
			.replace(" • ", " · ");
	if (
		/^(Explore|From a channel|Repeated interest|Close to a video)/.test(
			v.reason,
		)
	)
		return v.reason;
	if (v.reason.startsWith("Adjacent to "))
		return v.reason.replace(" • ", " · ");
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
	const seconds = v.seconds ?? 0;
	const clock = [Math.floor(seconds / 60) % 60, seconds % 60].map((n) =>
		String(n).padStart(2, "0"),
	);
	const duration =
		seconds >= 3600
			? [Math.floor(seconds / 3600), ...clock].join(":")
			: [Number(clock[0]), clock[1]].join(":");
	label.append(
		element(
			"small",
			v.creator +
				(seconds && state.settings.thumbnails === false
					? " · " + duration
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
		if (seconds) cover.append(element("span", duration, "duration"));
		a.append(cover);
	} else a.classList.add("text-only");
	a.append(label);
	const row = element("div", "", "row");
	const saved = state.saved.some((s) => s.id === v.id);
	const liked = state.liked?.includes(v.id) ?? false;
	const like = button(
		"For me",
		() => (liked ? action(v, "undo", "worth") : action(v, "worth")),
		"primary",
	);
	like.ariaPressed = String(liked);
	if (liked) {
		like.title = "Undo For me";
	}
	row.append(
		like,
		button("Not for me", () => action(v, "reject")),
		button(saved ? "Remove" : "Save", () =>
			action(v, saved ? "remove" : "save"),
		),
	);
	row.classList.add("actions");
	const icons = [
		"M7 10v11H3V10z M7 10l5-8q3 0 2 4l-1 3h6q3 0 2 4l-2 6q-.5 2-3 2H7",
		"M7 14V3H3v11z M7 14l5 8q3 0 2-4l-1-3h6q3 0 2-4l-2-6q-.5-2-3-2H7",
		saved ? "M4 12l5 5L20 6" : "M5 4Q5 3 6 3H18Q19 3 19 4V21L12 16 5 21Z",
	];
	row.querySelectorAll("button").forEach((control, i) => {
		const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
		control.classList.add("choice");
		icon.classList.add("icon");
		icon.setAttribute("viewBox", "0 0 24 24");
		icon.setAttribute("aria-hidden", "true");
		const line = document.createElementNS(icon.namespaceURI, "path");
		line.setAttribute("d", icons[i]);
		icon.append(line);
		control.prepend(icon);
	});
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
		const pct = Number(input.value);
		const visible = (earlier && state.previous?.[earlier - 1]) || state.feed;
		const actual =
			pct === state.settings.exploration &&
			visible.length &&
			visible.every((v) => v.reason && v.source !== "starter");
		if (pct === 0) mix.textContent = "Only channels you watch";
		else if (pct < 100 && actual) {
			const angles = visible.filter((v) =>
				v.reason?.startsWith("Explore"),
			).length;
			const channels = visible.filter((v) =>
				v.reason?.includes("New creator"),
			).length;
			mix.textContent =
				angles +
				" new " +
				(angles === 1 ? "angle" : "angles") +
				" · " +
				channels +
				" new " +
				(channels === 1 ? "channel" : "channels");
		} else if (pct <= 50)
			mix.textContent = n
				? n + " new " + (n === 1 ? "angle" : "angles") + " on familiar channels"
				: "Familiar topics · Mostly known channels";
		else if (pct === 100)
			mix.textContent = state.settings.audio_check
				? "Surprise me · English audio"
				: "Surprise me";
		else mix.textContent = `${n} unexplored · ${15 - n} familiar topics`;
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
				resetFeed();
				await call("settings", {
					...state.settings,
					exploration: Number(input.value),
				});
				if (state.stats.events && state.sample) {
					notice.textContent = "Updating your mix…";
					const batch = await call<{ added: number; returning?: number }>(
						"refresh",
					);
					if (!batch.added && !batch.returning)
						return "No matches for this mix yet.";
					return "Updated for " + input.value + "% exploration.";
				}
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
			"Deselect all, choose YouTube and YouTube Music, then select only history in JSON format. Import the ZIP or watch-history.json.",
		),
		file,
		element("small", "Keep Sift open during import."),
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
function compareTitles() {
	const box = element("details", "", "compare");
	const summary = element("summary", "Compare with YouTube");
	const body = element("section");
	const input = element("textarea");
	input.rows = 5;
	input.maxLength = 8000;
	input.spellcheck = false;
	input.autocomplete = "off";
	input.placeholder = "One YouTube Home title per line";
	input.ariaLabel = "YouTube Home titles";
	const status = element("p");
	status.role = "status";
	const start = button(
		"Start comparison",
		() => {
			const ours = state.feed.map((v) => v.title);
			const key = (t: string) =>
				t.normalize("NFKC").toLowerCase().replace(/\s+/g, " ").trim();
			const seen = new Set(ours.map(key));
			const theirs: string[] = [];
			for (const line of input.value.split(/\r?\n/)) {
				const id = key(line);
				if (!id || seen.has(id)) continue;
				seen.add(id);
				theirs.push(line.trim());
				if (theirs.length === ours.length) break;
			}
			if (!theirs.length) {
				status.textContent = "Add at least one different title.";
				return;
			}
			input.value = "";
			let wins = 0,
				skips = 0,
				i = 0;
			function round() {
				if (i === theirs.length) {
					body.replaceChildren(
						element("h2", "Your choices"),
						element(
							"p",
							`Sift ${wins} · YouTube ${i - wins - skips} · Neither ${skips}`,
						),
						element(
							"p",
							i === skips
								? "No preference recorded."
								: "Sift won " +
										Math.round((wins * 100) / (i - skips)) +
										"% of " +
										(i - skips) +
										" decided pairs.",
						),
						button("Start over", reset),
					);
					return;
				}
				const left = Math.random() < 0.5;
				const pick = (oursWon: boolean) => {
					if (oursWon) wins++;
					i++;
					round();
				};
				body.replaceChildren(
					element("h2", `Which would you watch? ${i + 1} / ${theirs.length}`),
					button(left ? ours[i] : theirs[i], () => pick(left)),
					button(left ? theirs[i] : ours[i], () => pick(!left)),
					button("Neither", () => {
						skips++;
						pick(false);
					}),
					button("Cancel", reset),
				);
			}
			round();
		},
		"primary",
	);
	function reset() {
		input.value = "";
		status.textContent = "";
		body.replaceChildren(
			element(
				"p",
				"Paste titles from YouTube Home. Your choices stay in this tab and won’t train Sift.",
			),
			input,
			start,
			status,
		);
	}
	reset();
	box.append(summary, body);
	return box;
}
function settings() {
	const s = state.settings;
	const preferences = element("section", "", "preferences");
	const control = (name: string, checked = false) => {
		const input = element("input");
		input.type = "checkbox";
		input.checked = checked;
		const label = element("label", name, "toggle");
		label.append(input);
		preferences.append(label);
		return input;
	};
	main.append(element("h1", "Settings"), preferences);
	const thumbnails = control(
		"Load thumbnails from YouTube",
		s.thumbnails !== false,
	);
	const shorts = control("Include short videos", s.shorts);
	const refill = control("Automatic refills", s.replenish);
	const related = control(
		"Find new channels for my interests",
		s.related_feeds,
	);
	const channels = control("Check channels I watch regularly", s.creator_feeds);
	const older = control("Include older uploads via Sift", s.older_uploads);
	older.disabled = !refill.checked || !channels.checked;
	channels.onchange = () => {
		older.disabled = !channels.checked;
		if (!channels.checked) older.checked = false;
	};
	channels.disabled = related.disabled = !refill.checked;
	refill.onchange = () => {
		related.disabled = channels.disabled = !refill.checked;
		older.disabled = !refill.checked || !channels.checked;
		if (!refill.checked)
			older.checked = related.checked = channels.checked = false;
	};
	const audio = control("Verify English audio at 100%", s.audio_check);
	preferences.append(
		element(
			"small",
			"Refills send channel IDs to YouTube. Older uploads and audio checks send public IDs via Sift. These can reveal interests.",
			"consent-note",
		),
	);
	const filters = element("details");
	const suppress = element("input");
	suppress.type = "text";
	suppress.value = s.suppress;
	suppress.ariaLabel = "Hidden words";
	suppress.placeholder = "Words or phrases, separated by commas";
	filters.append(element("summary", "Feed filters"));
	const hidden = element("label", "Hidden words");
	hidden.append(suppress);
	filters.append(hidden);
	function frequency(label: string, value = "") {
		const row = element("label", label);
		const input = element("input");
		input.type = "text";
		input.maxLength = 250;
		input.value = value;
		input.placeholder = "Topics or channels, separated by commas";
		row.append(input);
		filters.append(row);
		return input;
	}
	const less = frequency("Show less often", s.less_often);
	const rare = frequency("Show rarely", s.rarely);
	preferences.append(
		filters,
		button(
			"Save preferences",
			() =>
				run(async () => {
					await call("settings", {
						...s,
						shorts: shorts.checked,
						thumbnails: thumbnails.checked,
						replenish: refill.checked,
						creator_feeds: refill.checked && channels.checked,
						older_uploads: refill.checked && channels.checked && older.checked,
						related_feeds: refill.checked && related.checked,
						audio_check: audio.checked,
						languages: "en",
						suppress: suppress.value,
						less_often: less.value.trim(),
						rarely: rare.value.trim(),
					});
					if (
						audio.checked &&
						!s.audio_check &&
						s.exploration === 100 &&
						state.sample
					)
						await call("refresh");
					return "Preferences saved";
				}),
			"primary",
		),
	);
	const data = element("details", "", "private-tools");
	data.open = location.search === "?import";
	data.append(element("summary", "Import & data"));
	main.append(data);
	importer();
	const imported = main.lastElementChild;
	if (imported && imported !== data) data.append(imported);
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
		element("h2", "Import video list"),
		element("p", "JSON with id, title and creator."),
		upload,
	);
	data.append(catalogue);
	const controls = element("div", "", "data-controls");
	controls.append(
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
						resetFeed();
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
	data.append(controls);
	const version = installedVersion();
	if (version)
		data.append(
			element(
				"p",
				"Sift " + version + " · Refresh YouTube tabs after reloading.",
			),
			reloadControl(),
		);
	for (const v of state.blocks)
		main.append(button("Unblock " + v.creator, () => action(v, "unblock")));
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
	if (full && state.feed.length) main.append(compareTitles());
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
	if (state.settings.replenish)
		options.append(
			element(
				"small",
				`Reserve · ${state.supply ?? "Ready"} · ${state.catalogue.toLocaleString()} indexed`,
			),
		);
	main.append(row, options);
	if (!state.remaining) {
		const reset = new Date();
		reset.setUTCHours(24, 0, 0, 0);
		const when = reset.toLocaleTimeString("en", {
			hour: "numeric",
			minute: "2-digit",
		});
		status.textContent = state.settings.replenish
			? `Automatic refills on · Extra community lookups resume at ${when}.`
			: `Local rotation available. Online refills resume at ${when}.`;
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
		element("small", "Checks public video IDs with YouTube.", "lookup-hint"),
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
function interestTools(key: string, leaf: boolean) {
	const tools = element("section", "", "interest-tools");
	const results = element("div", "", "picks");
	const browse = button(
		"See picks",
		async () => {
			if (results.childElementCount) {
				results.replaceChildren();
				browse.textContent = "See picks";
				return;
			}
			browse.disabled = true;
			try {
				const { feed } = await call<{ feed: Video[] }>("focus", { key });
				results.append(
					...(feed.length
						? feed.map(card)
						: [element("p", "No other local picks for this interest yet.")]),
				);
				browse.textContent = "Close picks";
			} catch {
				results.textContent = "Couldn’t load picks. Try again.";
			} finally {
				browse.disabled = false;
			}
		},
		"primary",
	);
	const { weights = {}, moves = {} } = state.settings;
	const change = element("select");
	change.ariaLabel = "Adjust interest";
	change.add(
		new Option(
			weights[key] === 1
				? "More often"
				: weights[key] === -1
					? "Less often"
					: "Adjust interest",
			"",
		),
	);
	for (const [value, label] of [
		["more", "Show more"],
		["less", "Show less"],
		["normal", "Default frequency"],
		["hide", "Hide interest"],
	])
		change.add(new Option(label, value));
	if (moves[key]) change.add(new Option("Restore grouping", "undo"));
	else if (leaf) change.add(new Option("Separate bubble", "top"));
	else if (!Object.values(moves).includes(key))
		for (const t of state.interests) {
			const name = t.key ?? t.label;
			if (name !== key && !name.includes("/") && !moves[name])
				change.add(
					new Option(
						"Group with " + (state.settings.aliases?.[name] ?? t.label),
						"merge:" + name,
					),
				);
		}
	change.onchange = () => {
		const value = change.value;
		if (!value) return;
		const next = { ...weights };
		const layout = { ...moves };
		if (value === "undo") delete layout[key];
		else if (value === "top") layout[key] = "top";
		else if (value.startsWith("merge:")) layout[key] = value.slice(6);
		else if (value === "normal") delete next[key];
		else next[key] = value === "more" ? 1 : value === "less" ? -1 : -2;
		void run(async () => {
			await call("settings", {
				...state.settings,
				weights: next,
				moves: layout,
			});
			return "Interest updated.";
		});
	};
	tools.append(browse, change, results);
	return tools;
}
function installedVersion() {
	return typeof chrome === "undefined"
		? undefined
		: chrome.runtime?.getManifest?.().version;
}
function reloadControl() {
	return button("Reload Sift", () => chrome.runtime.reload());
}
function firstFeed() {
	const panel = element("section", "", "preferences");
	panel.append(element("h2", "Build your first feed"));
	if (state.settings.replenish) {
		panel.append(
			element(
				"p",
				state.supply === "Updating"
					? "Adding videos in the background. Refresh picks in a moment."
					: "No videos added yet. Check your connection or import a catalogue in Settings.",
			),
		);
	} else {
		const include = element("input");
		include.type = "checkbox";
		const label = element(
			"label",
			"Include channels I watch regularly",
			"toggle",
		);
		label.append(include);
		panel.append(
			element(
				"p",
				"Automatic refills download a public index and check YouTube feeds. Channel IDs can reveal interests. Your history stays on this device.",
			),
			label,
			button(
				"Enable automatic refills",
				() =>
					run(async () => {
						const latest = await call<State>("state");
						if (
							!latest.stats.events ||
							latest.settings.replenish ||
							latest.has_inventory
						)
							return "Feed setup changed. Check your current picks.";
						await call("settings", {
							...latest.settings,
							replenish: true,
							creator_feeds: include.checked,
						});
						notice.textContent = "Building your feed…";
						for (let attempt = 0; attempt < 30; attempt++) {
							await new Promise((resolve) => setTimeout(resolve, 1000));
							const next = await call<State>("state");
							if (
								!next.settings.replenish ||
								next.metrics.batches !== latest.metrics.batches ||
								next.settings.exploration !== latest.settings.exploration
							)
								return "";
							if (next.has_inventory) {
								const batch = await call<{ added: number; returning?: number }>(
									"refresh",
								);
								if (batch.added || batch.returning)
									return "Your feed is ready.";
								return "Still looking for matches. Refresh again as more videos arrive.";
							}
							if (next.supply === "Offline or paused")
								return "Refills paused. Try again later.";
						}
						return "Refills enabled. Refresh picks when more videos arrive.";
					}),
				"primary",
			),
		);
	}
	panel.append(
		button("Import a local catalogue", () => {
			page = "Settings";
			render();
			main.querySelector("details.private-tools")?.setAttribute("open", "");
			main
				.querySelector<HTMLElement>(
					'[aria-label="Independent video catalogue"]',
				)
				?.focus();
		}),
	);
	main.append(panel);
}
function render() {
	main.replaceChildren();
	const version = installedVersion();
	if (version && state.engine_version && version !== state.engine_version) {
		const warning = element("section");
		warning.role = "status";
		warning.append(
			element(
				"p",
				"Sift versions differ. Reload Sift, then refresh open YouTube tabs.",
			),
			reloadControl(),
		);
		main.append(warning);
	}
	expand.href = "popup.html?studio#" + page;
	if (full) {
		document.title = page + " · Sift";
		history.replaceState(null, "", "#" + page);
		document.body.dataset.page = page;
	}
	for (const b of tabs) b.ariaCurrent = String(b.textContent === page);
	if (page === "Settings") return settings();
	if (page === "Atlas") {
		const reload = button(
			"Reload",
			() =>
				run(async () => {
					await call("rebuild");
					return "Atlas updated.";
				}),
			"atlas-reload",
		);
		reload.title = "Reload Atlas";
		const aliases = state.settings.aliases ?? {};
		main.append(
			atlas(
				state.interests,
				aliases,
				(key, name) =>
					run(async () => {
						const next = { ...aliases };
						if (name) next[key] = name;
						else delete next[key];
						await call("settings", { ...state.settings, aliases: next });
						return "Atlas label updated locally.";
					}),
				reload,
				interestTools,
			),
		);
		const custom = Object.keys({
			...state.settings.weights,
			...state.settings.moves,
		});
		if (custom.length) {
			const restore = element("select");
			restore.ariaLabel = "Restore interest";
			restore.add(new Option("Restore an interest…", ""));
			for (const key of custom)
				restore.add(new Option(aliases[key] ?? key, key));
			restore.onchange = () => {
				const key = restore.value;
				if (!key) return;
				void run(async () => {
					const weights = { ...state.settings.weights },
						moves = { ...state.settings.moves };
					delete weights[key];
					delete moves[key];
					await call("settings", { ...state.settings, weights, moves });
					return "Interest restored.";
				});
			};
			main.append(restore);
		}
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
				resetFeed();
				notice.textContent =
					state.settings.audio_check && state.settings.exploration === 100
						? "Checking English audio…"
						: "Finding picks…";
				type Batch = { added: number; returning?: number };
				let r = await call<Batch>("refresh");
				// Only retry a confirmed empty selection. A short batch already
				// created impressions and must remain visible to the user.
				if (!r.added && !r.returning && state.settings.replenish) {
					notice.textContent = "Checking for new arrivals…";
					for (let i = 0; i < 12; i++) {
						await new Promise((resolve) => setTimeout(resolve, 1000));
						const latest = await call<State>("state");
						if (
							!latest.settings.replenish ||
							latest.settings.exploration !== state.settings.exploration ||
							latest.metrics?.batches !== state.metrics?.batches
						)
							break;
						if (latest.catalogue > state.catalogue) {
							r = await call<Batch>("refresh");
							break;
						}
						if (latest.supply !== "Updating") break;
					}
				}
				const returning = r.returning ?? 0;
				exhausted = !r.added && !returning;
				if (returning)
					return r.added
						? `${r.added} unseen · ${returning} shown earlier`
						: `${returning} earlier ${returning === 1 ? "pick" : "picks"} · No unseen matches left locally.`;
				if (r.added)
					return `${r.added} ${r.added === 1 ? "discovery" : "discoveries"}`;
				if (state.settings.replenish)
					return state.settings.audio_check &&
						state.settings.exploration === 100
						? "No more verified English picks yet."
						: "No new matches yet.";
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
			element("p", "Import your YouTube history to personalise Sift."),
			button("Try the starter collection", () => refresh.click(), "primary"),
		);
		main.append(hero);
		discovery();
		importer();
		return;
	}
	const row = element("div", "", "row");
	const personal = state.stats.events > 0 && state.sample > 0;
	const starter =
		personal &&
		state.feed.length > 0 &&
		state.feed.every((v) => v.source === "starter");
	row.append(
		element(
			"h1",
			personal
				? state.settings.exploration === 0
					? "Home"
					: state.settings.exploration === 100
						? "Explore"
						: "For you"
				: "Your selection",
		),
	);
	if (personal) personalRefresh(row, refresh);
	else {
		row.append(refresh);
		main.append(row);
	}
	const exploration = slider();
	if (personal && state.has_inventory === false) firstFeed();
	else if (
		personal &&
		state.has_inventory &&
		(starter || !state.feed.length) &&
		state.settings.exploration <= 50
	) {
		const panel = element("section", "", "refill");
		const old =
			state.stats.last &&
			Date.parse(state.stats.last) < Date.now() - 45 * 86400000;
		panel.append(
			element(
				"h2",
				old ? "Bring your history up to date" : "Find your first match",
			),
			element(
				"p",
				old
					? "Your latest watch is over 45 days old. Import recent history for familiar picks, or try new subjects and channels."
					: "Familiar picks need recent repeat watches or positive ratings. Try new subjects and channels while your catalogue grows.",
			),
			button(
				"Try 75% exploration",
				() => {
					exploration.value = "75";
					exploration.dispatchEvent(new Event("input"));
					exploration.dispatchEvent(new Event("change"));
				},
				"primary",
			),
			button("Import recent history", () => {
				page = "Settings";
				render();
				main.querySelector("details.private-tools")?.setAttribute("open", "");
				main
					.querySelector<HTMLElement>(
						'[aria-label="Watch history JSON or Takeout ZIP"]',
					)
					?.focus();
			}),
		);
		main.append(panel);
	} else if (personal && !state.feed.length)
		main.append(
			element(
				"small",
				state.settings.audio_check && state.settings.exploration === 100
					? "Refresh for verified English picks."
					: "No matches yet. Try another mix.",
				"shortfall",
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
				main.querySelector("details.private-tools")?.setAttribute("open", "");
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

	if (personal) {
		showPicks();
		return;
	}
	const grid = element("div", "", "picks");
	grid.append(...state.feed.map(card));
	main.append(grid);
}
let deck: string[] = [];
let cursor = 0;
let earlier = 0;
let toolsOpen = false;
function resetFeed() {
	deck = [];
	cursor = 0;
	earlier = 0;
	toolsOpen = false;
}
function showPicks() {
	const pages = [state.feed, ...(state.previous ?? [])];
	if (earlier >= pages.length) earlier = 0;
	const list = [...pages[earlier]].sort(
		(a, b) =>
			(a.returning_pick ?? 0) - (b.returning_pick ?? 0) ||
			(b.latest ?? 1) - (a.latest ?? 1),
	);
	const byId = new Map(list.map((v) => [v.id, v]));
	deck = deck.filter((id) => byId.has(id));
	cursor = Math.min(cursor, Math.max(0, deck.length - 1));
	const toolbar = element("div", "", "playbar");
	const redraw = () => {
		notice.replaceChildren();
		render();
	};
	const draw = button(
		deck.length ? "All picks" : "Pick for me",
		() => {
			if (deck.length) {
				deck = [];
				redraw();
				return;
			}
			deck = list.map((v) => v.id);
			for (let i = deck.length - 1; i > 0; i--) {
				const j = Math.floor(Math.random() * (i + 1));
				[deck[i], deck[j]] = [deck[j], deck[i]];
			}
			cursor = 0;
			redraw();
			main
				.querySelector<HTMLButtonElement>(".next-pick")
				?.focus({ preventScroll: true });
		},
		"pick-one",
	);
	draw.disabled = !list.length;
	toolbar.append(draw);
	if (pages.length > 1) {
		const older = element("select");
		older.ariaLabel = "Previous selections";
		pages.forEach((_, i) => {
			older.add(new Option(i ? "Earlier · " + i : "Latest", String(i)));
		});
		older.value = String(earlier);
		older.onchange = () => {
			earlier = Number(older.value);
			deck = [];
			redraw();
		};
		toolbar.append(older);
	}
	const panel = element("section", "", "sources-panel");
	for (const n of main.querySelectorAll(
		".sources,.refill-options,.lookup-hint",
	))
		panel.append(n);
	const toggle = button(
		"Search",
		() => {
			toolsOpen = !toolsOpen;
			toggle.ariaExpanded = String(toolsOpen);
			panel.hidden = !toolsOpen;
		},
		"source-toggle",
	);
	toggle.ariaExpanded = String(toolsOpen);
	toggle.title = "Search and refills";
	panel.hidden = !toolsOpen;
	toolbar.append(toggle);
	main.append(toolbar, panel);
	if (deck.length) {
		const feature = element("section", "", "spotlight");
		const controls = element("div", "", "row");
		const step = (d: number) => {
			cursor = (cursor + d + deck.length) % deck.length;
			redraw();
			main
				.querySelector<HTMLButtonElement>(d > 0 ? ".next-pick" : ".last-pick")
				?.focus({ preventScroll: true });
		};
		const prev = button("← Back", () => step(-1), "last-pick");
		const next = button("Next →", () => step(1), "next-pick");
		prev.disabled = next.disabled = deck.length < 2;
		const pos = element("strong", `${cursor + 1} / ${deck.length}`);
		pos.ariaLive = "polite";
		controls.append(prev, pos, next);
		const choice = byId.get(deck[cursor]);
		if (choice) {
			feature.append(controls, card(choice));
			feature.onkeydown = (e) => {
				if (
					e.target instanceof HTMLSelectElement ||
					busy ||
					e.altKey ||
					e.ctrlKey
				)
					return;
				if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
					e.preventDefault();
					step(e.key === "ArrowLeft" ? -1 : 1);
				}
				if (e.key === "Escape") draw.click();
			};
			main.append(feature);
		}
		return;
	}
	const grid = element("div", "", "picks");
	grid.append(...list.map(card));
	main.append(grid);
}
for (const tab of tabs)
	tab.onclick = () => {
		if (!busy && state) {
			resetFeed();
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
