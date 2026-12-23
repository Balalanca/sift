import { call } from "./api";
import { atlas, type Topic } from "./atlas";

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
};
type State = {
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
		languages: string;
		suppress: string;
	};
	languages: Record<string, number>;
	version: string;
	remaining: number;
	catalogue: number;
	sample: number;
	total: number;
};
const main = document.querySelector("main") as HTMLElement;
const notice = document.querySelector("#notice") as HTMLElement;
const connection = document.querySelector("#connection") as HTMLElement;
const tabs = document.querySelectorAll<HTMLButtonElement>("nav button");
let page = location.search === "?import" ? "Settings" : "Discover";
let state: State;
let busy = false;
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
function card(v: Video) {
	const item = element("article");
	const a = element("a", "", "video");
	a.href = `https://www.youtube.com/watch?v=${v.id}`;
	a.target = "_blank";
	a.rel = "noreferrer";
	const img = element("img");
	img.alt = "";
	img.width = 128;
	img.height = 76;
	img.loading = "lazy";
	img.referrerPolicy = "no-referrer";
	img.src = `https://i.ytimg.com/vi/${v.id}/mqdefault.jpg`;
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
	a.append(img, label);
	const row = element("div", "", "row");
	const saved = state.saved.some((s) => s.id === v.id);
	const menu = element("select");
	menu.ariaLabel = "Other feedback";
	for (const [key, name] of [
		["", "•••"],
		["more", "More like this"],
		["less", "Less like this"],
		["watched", "Watched"],
		["block", "Block creator"],
		["undo", "Undo"],
	])
		menu.add(new Option(name, key));
	menu.style.width = "52px";
	menu.onchange = () => {
		if (menu.value) action(v, menu.value);
	};
	row.append(
		button("Worth it", () => action(v, "worth")),
		button("Not for me", () => action(v, "reject")),
		button(saved ? "Remove" : "Save", () =>
			action(v, saved ? "remove" : "save"),
		),
		menu,
	);
	item.append(a, element("p", v.reason || "Saved for later"));
	if (v.status)
		item.append(
			element(
				"small",
				`${v.status === "available" ? "Embed available" : "Embed unavailable · playback may still work"} · ${v.checked?.slice(0, 10)}`,
			),
		);
	if (v.story && /^\d+$/.test(v.story)) {
		const source = element("a", "Community submission ↗");
		source.href = `https://news.ycombinator.com/item?id=${v.story}`;
		source.rel = "noreferrer";
		source.target = "_blank";
		item.append(source);
	}
	item.append(row);
	return item;
}
function slider() {
	const name = element("label", "Exploration");
	const value = element("strong", `${state.settings.exploration}%`);
	const row = element("div", "", "row");
	row.append(name, value);
	const input = element("input");
	input.type = "range";
	input.id = "intensity";
	name.htmlFor = input.id;
	input.value = String(state.settings.exploration);
	input.oninput = () => {
		value.textContent = `${input.value}%`;
	};
	input.onchange = () =>
		run(async () => {
			await call("settings", {
				...state.settings,
				exploration: Number(input.value),
			});
			return "Applies to your next refresh.";
		});
	main.append(row, input);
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
function youtube() {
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
	form.append(
		intro,
		input,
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
	main.append(panel);
}
function discovery() {
	if (state.gateway) youtube();
	const details = element("details");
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
					if (r.local)
						return "Used available local videos first. No online requests sent.";
					const notes = [
						r.added
							? `${r.added} picks from your expanded catalogue`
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
		element("small", `  ${state.remaining} online lookups left today (UTC)`),
	);
	main.append(details);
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
			"Model " +
				(state.version || "not built") +
				" · Detected languages " +
				(Object.keys(state.languages).join(", ") || "unknown"),
		),
	);
	const stats = state.stats;
	if (stats.first)
		main.append(
			element(
				"p",
				`${stats.first.slice(0, 10)} – ${stats.last?.slice(0, 10)} · ${stats.repeated} repeated videos · Top creator ${Math.round(stats.top_creator_share * 100)}% of views`,
			),
		);
	const reports = element("section");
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
			const rows = JSON.parse(await file.text());
			await call("catalogue", rows);
			return "Catalogue imported. Refresh Discover to use it.";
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
			`${state.sample} of ${state.total} distinct usable history titles modelled · ${state.catalogue} catalogue entries`,
		),
	);
	slider();
	const s = state.settings;
	const shorts = element("input");
	shorts.type = "checkbox";
	shorts.checked = s.shorts;
	const check = element("label", "Include short videos ");
	check.append(shorts);
	main.append(check);
	function field(name: string, value: string) {
		const label = element("label", name);
		const input = element("input");
		input.type = "text";
		input.value = value;
		label.append(input);
		main.append(label);
		return input;
	}
	const languages = field("Language codes (e.g. en, es)", s.languages);
	const suppress = field("Hide title phrases, separated by commas", s.suppress);
	main.append(
		button(
			"Save preferences",
			() =>
				run(async () => {
					await call("settings", {
						...s,
						shorts: shorts.checked,
						languages: languages.value,
						suppress: suppress.value,
					});
					return "Preferences saved";
				}),
			"primary",
		),
	);
	for (const v of state.blocks)
		main.append(button(`Unblock ${v.creator}`, () => action(v, "unblock")));
	const controls = element("section");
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
			`Sift 0.4.0 · Community search available on request. YouTube Data API gateway ${state.gateway ? "configured" : "disconnected"}. Thumbnails load from YouTube.`,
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
						return "Local data deleted";
					});
			},
			"danger",
		),
	);
	main.append(controls);
}
function render() {
	main.replaceChildren();
	for (const b of tabs) b.ariaCurrent = String(b.textContent === page);
	if (page === "Settings") return settings();
	if (page === "Atlas") {
		main.append(element("h1", "Interest Atlas"), atlas(state.interests));
		return;
	}
	if (page === "Watchlist") {
		main.append(element("h1", "Watchlist"));
		if (state.saved.length)
			main.append(
				element(
					"small",
					"Send up to 10 saved video IDs to YouTube to check embed availability. Results last seven days.",
				),
				button("Check availability", () =>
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
				...state.saved.map(card),
			);
		if (!state.saved.length)
			main.append(element("p", "Save a discovery to keep it here."));
		return;
	}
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
				const r = await call<{ added: number }>("refresh");
				return r.added
					? `${r.added} discoveries`
					: "No fresh matches. Your previous selection is still here.";
			}),
		"primary",
	);
	if (!state.stats.events && !state.feed.length) {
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
	row.append(element("h1", "Your selection"), refresh);
	main.append(row);
	slider();
	discovery();
	main.append(
		element("small", `${state.feed.length} picks · Local catalogue`),
		...state.feed.map(card),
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
