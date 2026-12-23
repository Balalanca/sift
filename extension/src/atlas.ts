export type Topic = {
	label: string;
	children?: Topic[];
	videos?: number;
	days?: number;
	strength: number;
	support: number;
	state: string;
	links: number[];
	votes?: number;
	community?: number;
	parent?: string;
	months?: Record<string, number>;
	lastDays?: number;
	spanDays?: number;
};
const palette = ["#eccb88", "#a1d9bd", "#8dc7be", "#d7bb81", "#84bca7"];
const compactNames: Record<string, string> = {
	"Role-playing games": "RPGs",
	Programming: "Coding",
	Mathematics: "Math",
	"Machine learning": "ML",
	"Personal finance": "Finance",
	"Film and TV": "Film & TV",
	"Strength training": "Strength",
	Computers: "PCs",
	Photography: "Photos",
};
const ns = "http://www.w3.org/2000/svg";
function shape<K extends keyof SVGElementTagNameMap>(
	tag: K,
	attrs: Record<string, string | number>,
) {
	const node = document.createElementNS(ns, tag);
	for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
	return node;
}
function dial(svg: SVGSVGElement) {
	const defs = shape("defs", {});
	for (const [i, tone] of palette.entries()) {
		const grad = shape("radialGradient", {
			id: `jade-${i}`,
			cx: "40%",
			cy: "30%",
			r: "76%",
		});
		for (const [offset, color, opacity] of [
			[0, tone, 0.22],
			[0.65, "#1b584b", 0.57],
			[0.94, "#10372f", 0.86],
			[1, tone, 0.23],
		] as const)
			grad.append(
				shape("stop", { offset, "stop-color": color, "stop-opacity": opacity }),
			);
		defs.append(grad);
	}
	svg.append(defs);
}
// The inner scale is decorative. Only disc area represents view count.
function bezel(
	group: SVGGElement,
	x: number,
	y: number,
	r: number,
	color: string,
) {
	if (r < 34) return;
	const ring = shape("ellipse", {
		cx: x,
		cy: y,
		rx: r - 4,
		ry: r - 4,
		fill: "none",
		stroke: color,
		opacity: 0.36,
		"stroke-width": 0.65,
		"pointer-events": "none",
	});
	group.append(ring);
	if (r > 52) {
		const ticks = shape("ellipse", {
			cx: x,
			cy: y,
			rx: r - 2.2,
			ry: r - 2.2,
			fill: "none",
			stroke: color,
			opacity: 0.65,
			"stroke-width": 2.5,
			"stroke-dasharray": "0.16 0.84",
			pathLength: 60,
			"pointer-events": "none",
		});
		group.append(ticks);
	}
}

type Disc = { x: number; y: number; r: number; topic: Topic };
function pack(items: Topic[], width: number, height: number): Disc[] {
	// Place each new disc tangent to one already placed. Pick the tightest
	// enclosing rectangle in the aspect ratio of the actual viewport.
	const placed: Disc[] = [];
	let left = 0,
		right = 0,
		top = 0,
		bottom = 0;
	const weight = (t: Topic) => Math.max(0.01, t.strength || t.support);
	const peak = Math.max(0.01, ...items.map((t) => weight(t)));
	for (const topic of [...items].sort((a, b) => weight(b) - weight(a))) {
		const r = Math.max(19, 83 * Math.sqrt(weight(topic) / peak));
		let x = 0,
			y = 0,
			best = Infinity;
		for (const a of placed) {
			for (let k = 0; k < 36; k++) {
				const angle = (k * Math.PI) / 18;
				const px = a.x + Math.cos(angle) * (a.r + r + 9),
					py = a.y + Math.sin(angle) * (a.r + r + 9);
				if (
					placed.some(
						(b) => (b.x - px) ** 2 + (b.y - py) ** 2 < (b.r + r + 8.99) ** 2,
					)
				)
					continue;
				const w = Math.max(right, px + r) - Math.min(left, px - r),
					h = Math.max(bottom, py + r) - Math.min(top, py - r);
				const score =
					Math.max(w / width, h / height) + 0.1 * (w / width + h / height);
				if (score < best) {
					best = score;
					x = px;
					y = py;
				}
			}
		}
		if (placed.length && !Number.isFinite(best)) x = right + r + 9;
		placed.push({ x, y, r, topic });
		left = Math.min(left, x - r);
		right = Math.max(right, x + r);
		top = Math.min(top, y - r);
		bottom = Math.max(bottom, y + r);
	}
	const scale = Math.min(width / (right - left), height / (bottom - top));
	return placed.map((n) => ({
		...n,
		x: (n.x - (right + left) / 2) * scale,
		y: (n.y - (bottom + top) / 2) * scale,
		r: n.r * scale,
	}));
}

export function atlas(
	source: Topic[],
	aliases: Record<string, string> = {},
	rename?: (key: string, name: string) => void,
) {
	const topics: Topic[] = source.map((t) => ({
		...t,
		label: aliases[t.label] || t.label,
		children: t.children?.map((c) => ({
			...c,
			label: aliases[t.label + "/" + c.label] || c.label,
		})),
	}));
	const box = document.createElement("div");
	if (!topics.length) {
		box.textContent =
			"No recurring subjects yet. A topic needs three distinct English videos across two or more days.";
		return box;
	}
	const picker = document.createElement("select");
	picker.ariaLabel = "Focus an interest";
	picker.add(new Option("All interests", ""));
	const svg = shape("svg", {
		viewBox: "0 0 370 316",
		role: "group",
		"aria-label": "Interest map. Select a subject to explore it.",
	});
	svg.classList.add("map");
	const tools = document.createElement("div");
	tools.className = "map-tools";
	const back = document.createElement("button");
	back.ariaLabel = "Reset interest map";
	back.textContent = "Overview";
	const legend = document.createElement("small");
	const info = document.createElement("p");
	info.setAttribute("aria-live", "polite");
	const trend = document.createElement("div");
	trend.className = "trend";
	tools.append(picker, back);
	box.className = "atlas";
	const viewport = document.createElement("div");
	viewport.className = "viewport";
	const zoom = document.createElement("button");
	zoom.textContent = "2×";
	zoom.ariaLabel = "Toggle map zoom";
	zoom.ariaPressed = "false";
	zoom.onclick = () => {
		const on = zoom.ariaPressed !== "true";
		zoom.ariaPressed = String(on);
		zoom.textContent = on ? "1×" : "2×";
		svg.style.width = on ? "200%" : "100%";
		viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
		viewport.scrollTop = (viewport.scrollHeight - viewport.clientHeight) / 2;
	};
	tools.append(zoom);
	viewport.append(svg);
	const editor = document.createElement("form");
	editor.className = "rename";
	box.append(tools, viewport, legend, info, trend, editor);

	for (const [i, t] of topics.entries()) {
		picker.add(new Option(t.label, String(i)));
		for (const [j, c] of (t.children ?? []).entries())
			picker.add(new Option(`${t.label} › ${c.label}`, `${i}.${j}`));
	}
	function describe(t: Topic) {
		const days = t.days ? ` across ${t.days} days` : "";
		const recent =
			t.lastDays === undefined
				? ""
				: t.lastDays === 0
					? " · Today"
					: ` · ${t.lastDays}d ago`;
		info.textContent = `${t.label} · ${t.state} · ${t.support} views · ${t.videos ?? t.support} videos${days}${recent}`;
		const months = Object.entries(t.months ?? {}).slice(-12);
		const peak = Math.max(1, ...months.map(([, v]) => v));
		trend.replaceChildren();
		for (const [month, count] of months) {
			const bar = document.createElement("span");
			bar.style.height = `${Math.max(3, (30 * count) / peak)}px`;
			bar.ariaLabel = bar.title = `${month} · ${count} views`;
			bar.role = "img";
			trend.append(bar);
		}
	}
	function paint() {
		const selected = picker.value;
		const [parent, child] = selected.split(".").map(Number);
		const active = selected ? topics[parent] : undefined;
		const visible = active ? [active] : topics;
		const height = Math.max(316, Math.round(100 * Math.sqrt(visible.length)));
		svg.setAttribute("viewBox", `0 0 370 ${height}`);
		svg.style.aspectRatio = `370 / ${height}`;
		back.disabled = !active;
		back.hidden = !active;
		legend.textContent = active
			? "Select Overview to see all interests."
			: "Larger circles reflect more recent, repeated viewing.";
		info.textContent = "Select any circle to explore its activity.";
		trend.replaceChildren();
		editor.replaceChildren();
		if (active) {
			describe(active.children?.[child] ?? active);
			const original = source[parent];
			const leaf = original.children?.[child];
			const key = leaf ? original.label + "/" + leaf.label : original.label;
			if (rename) {
				const field = document.createElement("input");
				field.ariaLabel = "Custom Atlas label";
				field.placeholder = leaf?.label ?? original.label;
				field.maxLength = 36;
				field.value = aliases[key] ?? "";
				const save = document.createElement("button");
				save.textContent = "Rename";
				editor.append(field, save);
				if (aliases[key]) {
					const reset = document.createElement("button");
					reset.type = "button";
					reset.textContent = "Restore";
					reset.onclick = () => rename(key, "");
					editor.append(reset);
				}
				editor.onsubmit = (e) => {
					e.preventDefault();
					rename(key, field.value.trim());
				};
			}
		}
		info.className = "map-info";
		legend.className = "map-key";
		svg.replaceChildren();
		dial(svg);
		function label(
			parentNode: SVGGElement,
			text: string,
			x: number,
			y: number,
			width: number,
			size: number,
		) {
			const node = shape("text", {
				x,
				y,
				"text-anchor": "middle",
				"dominant-baseline": "middle",
			});
			node.style.fontSize = `${size}px`;
			node.textContent = text;
			parentNode.append(node);
			const max = Math.max(2, Math.floor(width / (size * 0.46)));
			if (text.length > max)
				node.textContent = `${text.slice(0, max - 1).trimEnd()}…`;
			if ((node.textContent?.length ?? 0) * size * 0.62 > width) {
				node.setAttribute("textLength", String(width));
				node.setAttribute("lengthAdjust", "spacingAndGlyphs");
			}
		}
		function hit(
			g: SVGGElement,
			t: Topic,
			x: number,
			y: number,
			r: number,
			key: string,
			color: string,
			tint: number,
		) {
			const c = shape("circle", {
				cx: x,
				cy: y,
				r,
				fill: `url(#jade-${tint})`,
				role: "button",
				tabindex: 0,
				"aria-label": t.label,
				"aria-pressed": String(key === selected),
			});
			c.style.stroke = color;
			const title = shape("title", {});
			title.textContent = `${t.label} · ${t.support} views`;
			c.append(title);
			function choose() {
				picker.value = key;
				paint();
				svg
					.querySelector<SVGCircleElement>("circle[aria-pressed=true]")
					?.focus({ preventScroll: true });
			}
			if (!active) {
				const summary = () => {
					legend.textContent = `${t.label} · ${t.support} views`;
				};
				const reset = () => {
					if (picker.value) return;
					legend.textContent =
						"Larger circles reflect more recent, repeated viewing.";
				};
				c.onmouseenter = summary;
				c.onfocus = summary;
				c.onmouseleave = reset;
				c.onblur = reset;
			}
			c.onclick = choose;
			c.onkeydown = (e) => {
				if (e.key === "Enter" || e.key === " ") {
					e.preventDefault();
					choose();
				}
			};
			g.append(c);
		}
		for (const disc of pack(visible, 342, height - 28)) {
			const t = disc.topic;
			const i = topics.indexOf(t),
				tint = i % palette.length,
				color = palette[tint];
			const x = 185 + disc.x,
				y = height / 2 + disc.y,
				r = disc.r;
			const group = shape("g", { class: "family" });
			svg.append(group);
			hit(group, t, x, y, r, String(i), color, tint);
			bezel(group, x, y, r, color);
			const children = t.children ?? [];
			const font = active ? 19 : Math.max(10, Math.min(17, r * 0.28));
			if (active && !children.length) {
				label(group, t.label, x, y - 83, 190, 20);
				label(group, String(t.support), x, y - 35, 170, 41);
				group.lastElementChild?.classList.add("dial-total");
				label(group, "RECORDED VIEWS", x, y - 5, 165, 10);
				const values = Object.entries(t.months ?? {}).slice(-6);
				if (values.length) {
					const peak = Math.max(1, ...values.map(([, v]) => v));
					const step = Math.min(48, 182 / values.length);
					const series = shape("g", {
						class: "series",
						"pointer-events": "none",
					});
					group.append(series);
					for (const [k, [month, v]] of values.entries()) {
						const bx = x + (k - (values.length - 1) / 2) * step;
						const h = Math.max(3, (38 * v) / peak);
						const monthName = new Date(`${month}-01T00:00:00Z`).toLocaleString(
							"en",
							{ month: "short", timeZone: "UTC" },
						);
						series.append(
							shape("rect", {
								x: bx - 8,
								y: y + 64 - h,
								width: 16,
								height: h,
								rx: 3,
								fill: k === values.length - 1 ? "#ebca86" : "#a2cfb7",
							}),
						);
						label(series, String(v), bx, y + 55 - h, step - 1, 11);
						label(series, monthName, bx, y + 78, step - 1, 11);
					}
				}
				legend.textContent = "Views by active month · up to six shown";
				trend.replaceChildren();
				continue;
			}
			const short = !active && r < 36;
			const name = short ? (compactNames[t.label] ?? t.label) : t.label;
			const words = name.split(" ");
			const lines =
				words.length >= 2 && name.length * font * 0.56 > r * 1.35
					? [words[0], words.slice(1).join(" ")]
					: [name];
			const count = !children.length && r >= 39;
			const baseline =
				y - (children.length ? r * (short ? 0.31 : 0.43) : count ? 7 : 0);
			if (count)
				label(
					group,
					`${String(t.support)} views`,
					x,
					y + (font * lines.length) / 2 + 6,
					1.5 * r,
					Math.min(12, r * 0.25),
				);
			for (const [k, s] of lines.entries()) {
				label(
					group,
					s,
					x,
					baseline + (k - (lines.length - 1) / 2) * (font + 1),
					(children.length ? 1.57 : 1.85) * r,
					font,
				);
			}
			if (!children.length) continue;
			const inner = pack(children, r * 1.32, r * 0.83);
			for (const d of inner) {
				const j = children.indexOf(d.topic);
				const cx = x + d.x,
					cy = y + r * (short ? 0.33 : 0.19) + d.y;
				const cr = Math.min(d.r, r * (short ? 0.25 : 0.32));
				const g = shape("g", { class: "satellite" });
				group.append(g);
				hit(g, d.topic, cx, cy, cr, `${i}.${j}`, color, tint);
				if (!active && cr >= 7)
					label(
						g,
						String(d.topic.support),
						cx,
						cy,
						1.56 * cr,
						Math.max(9, Math.min(12, cr * 0.75)),
					);
				if (active && cr >= 17)
					label(g, d.topic.label, cx, cy, 1.9 * cr, Math.min(13, cr * 0.43));
			}
		}
	}
	back.onclick = () => {
		picker.value = "";
		paint();
	};
	picker.onchange = paint;
	svg.onkeydown = (e) => {
		if (e.key === "Escape" || e.key === "Home") {
			e.preventDefault();
			back.click();
			picker.focus();
		}
	};
	paint();
	return box;
}
