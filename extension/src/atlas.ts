import { drift } from "./drift";
export type Topic = {
	key?: string;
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
const palette = ["#ff667a", "#f1f3fc", "#8bcaff", "#d6b7ff", "#ffa888"];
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
function stars(svg: SVGSVGElement, height: number) {
	// Repeatable positions keep the sky still as the selection changes.
	let seed = 414;
	const random = () => {
		seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
		return seed / 4294967296;
	};
	const sky = shape("g", {
		"aria-hidden": "true",
		"pointer-events": "none",
		class: "stars",
	});
	for (let i = 0; i < height * 0.92; i++) {
		const x = random() * 370,
			y = random() * height;
		const r = 0.18 + random() ** 4 * 0.62;
		const bright = i % 35 === 0;
		sky.append(
			shape("path", {
				d: bright
					? "M0 -3 .35 -.35 2.5 0 .35 .35 0 3 -.35 .35 -2.5 0 -.35 -.35Z"
					: "M0 0h.01",
				transform: `translate(${x.toFixed(2)} ${y.toFixed(2)})`,
				fill: "#f1fcff",
				stroke: i % 3 ? "#faffff" : "#abceff",
				"stroke-width": bright ? 0.2 : r * 2,
				"stroke-linecap": "round",
				opacity: 0.18 + random() * 0.62,
			}),
		);
	}
	svg.append(sky);
}
function dial(svg: SVGSVGElement) {
	const defs = shape("defs", {});
	for (const [i, tone] of palette.entries()) {
		const grad = shape("radialGradient", {
			id: `cell-${i}`,
			cx: "40%",
			cy: "30%",
			r: "76%",
		});
		for (const [offset, color, opacity] of [
			[0, tone, 0.36],
			[0.58, "#252940", 0.64],
			[0.9, "#101426", 0.89],
			[1, tone, 0.42],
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
				const px = a.x + Math.cos(angle) * (a.r + r + 6),
					py = a.y + Math.sin(angle) * (a.r + r + 6);
				if (
					placed.some(
						(b) => (b.x - px) ** 2 + (b.y - py) ** 2 < (b.r + r + 5.99) ** 2,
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
		if (placed.length && !Number.isFinite(best)) x = right + r + 6;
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
	reload?: HTMLButtonElement,
	customize?: (key: string, leaf: boolean) => HTMLElement,
) {
	const topics: Topic[] = source.map((t) => ({
		...t,
		label: aliases[t.key ?? t.label] || t.label,
		children: t.children?.map((c) => ({
			...c,
			label: aliases[c.key ?? t.label + "/" + c.label] || c.label,
		})),
	}));
	const box = document.createElement("div");
	if (!topics.length) {
		box.textContent = "No recurring interests yet.";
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
	back.ariaLabel = "Back to all interests";
	back.textContent = "← Back";
	back.title = "All interests (Esc)";
	back.className = "map-back";
	const legend = document.createElement("small");
	const info = document.createElement("p");
	info.setAttribute("aria-live", "polite");
	const trend = document.createElement("div");
	trend.className = "trend";
	tools.append(back, picker);
	if (reload) tools.append(reload);
	box.className = "atlas";
	const viewport = document.createElement("div");
	viewport.className = "viewport";
	let overviewTop = 0;
	let focused = false;
	viewport.append(svg);
	const editor = document.createElement("form");
	editor.className = "rename";
	const controls = document.createElement("div");
	box.append(tools, controls, viewport, legend, info, trend, editor);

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
		const unique =
			t.videos && t.videos !== t.support ? " · " + t.videos + " videos" : "";
		info.textContent =
			t.label +
			" · " +
			t.support +
			(t.support === 1 ? " view" : " views") +
			unique +
			days +
			recent +
			(t.state ? " · " + t.state : "");
		const months = Object.entries(t.months ?? {}).slice(-12);
		const peak = Math.max(1, ...months.map(([, v]) => v));
		trend.replaceChildren();
		if (months.length) {
			const caption = document.createElement("small");
			caption.textContent = "Monthly views";
			trend.append(caption);
		}
		for (const [month, count] of months) {
			const bar = document.createElement("span");
			bar.style.height = `${Math.max(3, (30 * count) / peak)}px`;
			bar.ariaLabel = bar.title = `${month} · ${count} views`;
			bar.role = "img";
			const column = document.createElement("div");
			const monthLabel = document.createElement("small");
			monthLabel.textContent = new Date(month + "-01T00:00:00Z")
				.toLocaleString("en", { month: "short", timeZone: "UTC" })
				.slice(0, months.length > 6 ? 1 : 3);
			column.append(bar, monthLabel);
			trend.append(column);
		}
	}
	let frame = 0;
	function paint() {
		if (frame) cancelAnimationFrame(frame);
		const selected = picker.value;
		const [parent, child] = selected.split(".").map(Number);
		const active = selected ? topics[parent] : undefined;
		const visible = active ? [active] : topics;
		const height = Math.max(316, Math.round(100 * Math.sqrt(visible.length)));
		svg.setAttribute("viewBox", `0 0 370 ${height}`);
		svg.style.aspectRatio = `370 / ${height}`;
		if (active && !focused) overviewTop = viewport.scrollTop;
		focused = !!active;
		if (reload) reload.hidden = focused;
		back.disabled = !active;
		back.hidden = !active;
		legend.textContent = active ? "" : "Size reflects recent viewing.";
		info.textContent = "";
		trend.replaceChildren();
		editor.replaceChildren();
		controls.replaceChildren();
		if (active) {
			describe(active.children?.[child] ?? active);
			const original = source[parent];
			const leaf = original.children?.[child];
			const key =
				leaf?.key ??
				(leaf
					? original.label + "/" + leaf.label
					: (original.key ?? original.label));
			if (customize) controls.append(customize(key, key.includes("/")));
			if (rename) {
				const field = document.createElement("input");
				field.type = "text";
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
		stars(svg, height);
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
				fill: `url(#cell-${tint})`,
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
				if (active && selected === key) {
					back.click();
					return;
				}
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
					legend.textContent = "Size reflects recent viewing.";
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
		const discs = pack(visible, 342, height - 28);
		const groups: SVGGElement[] = [];
		for (const disc of discs) {
			const t = disc.topic;
			const i = topics.indexOf(t),
				tint = i % palette.length,
				color = palette[tint];
			const x = 185 + disc.x,
				y = height / 2 + disc.y,
				r = disc.r;
			const group = shape("g", { class: "family" });
			if (!active) {
				groups.push(group);
				group.classList.add("floating");
			}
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
								fill: k === values.length - 1 ? "#ff5366" : "#c8c9d2",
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
		viewport.scrollTop = active ? 0 : overviewTop;
		if (active || !window.requestAnimationFrame || !window.matchMedia) return;
		const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
		const motion = drift(discs);
		let last = 0;
		function animate(now: number) {
			if (!svg.isConnected) return;
			frame = requestAnimationFrame(animate);
			const dt = Math.min(0.04, (now - last) / 1000);
			last = now;
			if (reduced.matches) {
				if (groups[0].hasAttribute("transform"))
					for (const group of groups) group.removeAttribute("transform");
				return;
			}
			if (
				svg.matches(":focus-within,:active") ||
				svg.querySelector("circle:hover")
			)
				return;
			motion.step(dt);
			for (const [i, g] of groups.entries()) {
				const { dx, dy } = motion.bodies[i];
				// Move the entire SVG subtree, including its rim, title, hit area and children.
				g.setAttribute(
					"transform",
					"translate(" + dx.toFixed(3) + " " + dy.toFixed(3) + ")",
				);
			}
		}
		frame = requestAnimationFrame(animate);
	}
	back.onclick = () => {
		picker.value = "";
		paint();
		picker.focus({ preventScroll: true });
	};
	picker.onchange = paint;
	svg.onclick = (e) => {
		if (focused && e.target === svg) back.click();
	};
	box.onkeydown = (e) => {
		if (
			focused &&
			(e.key === "Escape" ||
				(e.key === "Home" && e.target instanceof SVGElement))
		) {
			e.preventDefault();
			e.stopPropagation();
			back.click();
		}
	};
	paint();
	return box;
}
