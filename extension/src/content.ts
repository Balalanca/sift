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
		"display:block;position:relative;min-height:32px;width:100%;clear:both";
	host.dataset.id = id;
	const root = host.attachShadow({ mode: "closed" });
	const css = document.createElement("style");
	css.textContent =
		"div{display:flex;align-items:center;gap:6px;margin:6px 0;font:13px system-ui;color:var(--yt-spec-text-primary)}button,select{background:#e2f5ef;color:#194637;border:0;border-radius:20px;padding:7px;cursor:pointer}";
	const bar = document.createElement("div");
	const status = document.createElement("span");
	status.role = "status";
	bar.append("Sift");
	let pending = false;
	async function submit(kind: string) {
		if (pending || new URL(location.href).searchParams.get("v") !== id) return;
		pending = true;
		const title =
			target?.querySelector("h1")?.textContent?.trim() || document.title;
		const creator = document
			.querySelector("ytd-watch-metadata #owner #channel-name a")
			?.textContent?.trim();
		try {
			status.textContent = creator
				? (await chrome.runtime.sendMessage({ id, kind, title, creator }))
					? kind === "undo"
						? "Undone"
						: "Recorded"
					: "Sift offline"
				: "Creator unavailable";
		} catch {
			status.textContent = "Reload this tab";
		} finally {
			pending = false;
		}
	}
	for (const [kind, label] of [
		["worth", "Worth it"],
		["reject", "Not for me"],
	]) {
		const button = document.createElement("button");
		button.textContent = label;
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
	bar.append(menu, status);
	root.append(css, bar);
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
