function mark(path: string, size = 18, view = 24) {
	const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
	svg.setAttribute("viewBox", `0 0 ${view} ${view}`);
	svg.setAttribute("width", String(size));
	svg.setAttribute("height", String(size));
	svg.setAttribute("aria-hidden", "true");
	const line = document.createElementNS(svg.namespaceURI, "path");
	line.setAttribute("d", path);
	svg.append(line);
	return svg;
}
function mount() {
	const old = document.querySelector("#sift-feedback");
	const id = new URL(location.href).searchParams.get("v");
	if (location.pathname !== "/watch" || !id) {
		old?.remove();
		return;
	}
	const target =
		document.querySelector("ytd-watch-metadata #title h1")?.closest("#title") ??
		document.querySelector("ytd-watch-metadata #title");
	if (
		!target ||
		(target.nextElementSibling === old && old?.getAttribute("data-id") === id)
	)
		return;
	old?.remove();
	const host = document.createElement("div");
	host.id = "sift-feedback";
	host.style.cssText =
		"display:block;position:relative;width:100%;min-width:0;clear:both;container-type:inline-size";
	host.dataset.id = id;
	const root = host.attachShadow({ mode: "closed" });
	const css = document.createElement("style");
	css.textContent = `
:host{color-scheme:dark}
*{box-sizing:border-box}
.wrap{display:flex;align-items:center;gap:6px 12px;flex-wrap:wrap;padding:9px 0 5px;text-align:left;direction:ltr;font:500 13px/1.2 "Segoe UI",Roboto,Arial,sans-serif}
.bar{display:inline-flex;align-items:center;max-width:100%;gap:2px;border-radius:24px;padding:3px;background:linear-gradient(112deg,#0d493b,#062d26 72%);box-shadow:inset 0 0 0 1px #bda36c66,0 1px 3px #001c161f;color:#f7f3e7}
.brand{display:flex;align-items:center;gap:6px;padding:0 12px 0 9px;margin-right:3px;border-right:1px solid #dbbd804f;color:#edce8f;font:20px/1 Georgia,serif;letter-spacing:-.4px}
svg{display:block;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round;flex:none}
button,.more{display:inline-flex;align-items:center;justify-content:center;gap:7px;position:relative;border:0;border-radius:18px;background:transparent;color:inherit;cursor:pointer;height:32px;padding:0 11px;font:inherit;white-space:nowrap;transition:background .15s,color .15s}
button svg{color:#ebcc8d}
button+button svg{color:#afcebf}
button:hover,.more:hover{background:#ffffff19}
button:focus-visible,.more:focus-within{outline:2px solid #ffdc96;outline-offset:-2px}
button[aria-pressed=true]{background:#e8c887;color:#092f27}
button[aria-pressed=true] svg{color:inherit}
button:first-of-type[aria-pressed=true] svg{fill:currentColor}
.more{height:32px;width:32px;padding:0;color:#e5c787;background:#001d1738}
.more svg{stroke-width:3.2}
select{position:absolute;inset:0;width:100%;height:100%;cursor:pointer;opacity:0}
option{background:#0b352c;color:#fff4db;font:14px "Segoe UI",sans-serif}
.status{color:var(--yt-spec-text-secondary,#687c73);font-size:12px}
.status:empty{display:none}
[aria-busy=true]{cursor:progress;opacity:.8}
@container(max-width:365px){button{padding:0 7px;gap:4px}.brand{padding:0 8px 0 6px;gap:4px;font-size:18px}.wrap{font-size:12px}}
@container(max-width:305px){.brand span{display:none}button{padding:0 5px}}
@container(max-width:251px){button span{display:none}.brand{margin:0}button{width:34px}}
@container(max-width:154px){.bar{flex-wrap:wrap}.brand{display:none}}
@media(prefers-reduced-motion:reduce){button,.more{transition:none}}
@media(forced-colors:active){.bar,button,.more{border:1px solid ButtonText}button[aria-pressed=true]{outline:2px solid Highlight}}
`;
	const wrap = document.createElement("div");
	wrap.className = "wrap";
	const bar = document.createElement("div");
	bar.className = "bar";
	bar.role = "group";
	bar.ariaLabel = "Rate this video in Sift";
	const status = document.createElement("span");
	status.className = "status";
	status.role = "status";
	const brand = document.createElement("div");
	brand.className = "brand";
	const name = document.createElement("span");
	name.textContent = "Sift";
	brand.append(
		mark(
			"M16 1 31 16 16 31 1 16Z M7 16 16 7H22L13 16H19L10 25H16L25 16",
			22,
			32,
		),
		name,
	);
	bar.append(brand);
	let clearStatus = 0;
	const ratings = new Map<string, HTMLButtonElement>();
	const actions: string[] = [];
	let pending = false;
	async function submit(kind: string) {
		if (pending || new URL(location.href).searchParams.get("v") !== id) return;
		pending = true;
		window.clearTimeout(clearStatus);
		bar.setAttribute("aria-busy", "true");
		status.textContent = "Saving…";
		const title =
			target?.querySelector("h1")?.textContent?.trim() || document.title;
		const creator = document
			.querySelector("ytd-watch-metadata #owner #channel-name a")
			?.textContent?.trim();
		try {
			if (!creator) {
				status.textContent = "Creator unavailable";
				return;
			}
			const ok = await chrome.runtime.sendMessage({ id, kind, title, creator });
			if (!ok) {
				status.textContent = "Sift offline · Try again";
				return;
			}
			if (kind === "undo") actions.pop();
			else if (actions.at(-1) !== kind) actions.push(kind);
			const active = actions
				.slice()
				.reverse()
				.find((action) => ratings.has(action));
			for (const [key, control] of ratings)
				control.setAttribute("aria-pressed", String(key === active));
			status.textContent =
				kind === "undo"
					? "Undone"
					: kind === "block"
						? "Creator blocked"
						: "Saved in Sift";
			clearStatus = window.setTimeout(() => {
				status.textContent = "";
			}, 2400);
		} catch {
			status.textContent = "Reload this tab";
		} finally {
			pending = false;
			bar.removeAttribute("aria-busy");
		}
	}
	for (const [kind, label] of [
		["worth", "Worth it"],
		["reject", "Not for me"],
	]) {
		const button = document.createElement("button");
		button.type = "button";
		button.ariaLabel = label;
		button.title = label;
		button.setAttribute("aria-pressed", "false");
		ratings.set(kind, button);
		const text = document.createElement("span");
		text.textContent = label;
		button.append(
			mark(
				kind === "worth"
					? "M12 2.5 15 8.6 21.7 9.6 16.8 14.3 18 21 12 17.8 6 21 7.2 14.3 2.3 9.6 9 8.6Z"
					: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M8 12h8",
			),
			text,
		);
		button.onclick = (e) => {
			if (e.isTrusted) void submit(kind);
		};
		bar.append(button);
	}
	const menu = document.createElement("select");
	menu.ariaLabel = "More Sift actions";
	for (const [kind, label] of [
		["", "More"],
		["more", "More like this"],
		["less", "Less like this"],
		["block", "Block creator"],
		["undo", "Undo"],
	])
		menu.add(new Option(label, kind));
	menu.onchange = (e) => {
		if (e.isTrusted && menu.value) void submit(menu.value);
		menu.selectedIndex = 0;
	};
	const more = document.createElement("div");
	more.className = "more";
	menu.title = "More Sift actions";
	more.append(mark("M5 12h.2M12 12h.2M19 12h.2", 20), menu);
	bar.append(more);
	wrap.append(bar, status);
	root.append(css, wrap);
	target.after(host);
}
// The watch header can be attached or replaced after YouTube's navigation events.
// Retry briefly without observing playback or maintaining a permanent DOM observer.
let pendingMount: number[] = [];
function scheduleMount() {
	for (const timer of pendingMount) window.clearTimeout(timer);
	mount();
	pendingMount =
		location.pathname === "/watch"
			? [120, 500, 1300, 3000, 6000, 12000, 20000].map((delay) =>
					window.setTimeout(mount, delay),
				)
			: [];
}
document.addEventListener("yt-navigate-finish", scheduleMount);
document.addEventListener("yt-page-data-updated", scheduleMount);
window.addEventListener("popstate", scheduleMount);
scheduleMount();
