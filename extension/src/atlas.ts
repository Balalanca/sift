export type Topic = {
	label: string;
	children?: Topic[];
	featured?: boolean;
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
const palette = [
	"#44ffae",
	"#ff566c",
	"#54dfff",
	"#ffb65c",
	"#c788ff",
	"#ff87d8",
	"#b8f754",
];
const ns = "http://www.w3.org/2000/svg";
function shape<K extends keyof SVGElementTagNameMap>(
	tag: K,
	attrs: Record<string, string | number>,
) {
	const node = document.createElementNS(ns, tag);
	for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
	return node;
}
function glass(svg: SVGSVGElement) {
	const defs = shape("defs", {});
	function radial(
		id: string,
		stops: [number, string, number][],
		fx = "50%",
		fy = "50%",
	) {
		const gradient = shape("radialGradient", { id, fx, fy });
		for (const [offset, color, opacity] of stops)
			gradient.append(
				shape("stop", { offset, "stop-color": color, "stop-opacity": opacity }),
			);
		defs.append(gradient);
	}
	radial("shell", [
		[0, "#151330", 0.18],
		[0.66, "#241333", 0.38],
		[0.76, "#3c2a52", 0.53],
		[0.86, "#fff0ff", 0.17],
		[0.95, "#ffdbeb", 0.52],
		[1, "#fff7fa", 0.88],
	]);
	radial("pearl", [
		[0, "#ffffff", 0.99],
		[0.28, "#ffffff", 0.89],
		[1, "#ffffff", 0],
	]);
	for (const [index, color] of palette.entries()) {
		radial(
			`plasma-${index}`,
			[
				[0, "#ffffff", 0.79],
				[0.22, color, 0.94],
				[0.6, color, 0.62],
				[0.88, color, 0.83],
				[1, "#fffaff", 0.83],
			],
			"28%",
			"19%",
		);
		radial(`bloom-${index}`, [
			[0, color, 0.58],
			[0.58, color, 0.27],
			[0.78, color, 0.105],
			[1, color, 0],
		]);
		const orb = shape("g", { id: `orb-${index}` });
		orb.append(
			shape("ellipse", { rx: 145, ry: 145, fill: `url(#bloom-${index})` }),
			shape("ellipse", {
				rx: 70,
				ry: 70,
				fill: `url(#plasma-${index})`,
				stroke: color,
				"stroke-width": 2,
			}),
			shape("path", {
				d: [
					"M-64 -18 Q-35 -22 -12 -3 Q-4 -2 -1 -11 T34 -56 Q11 -24 7 -5 Q-1 6 13 61 Q-3 49 -6 15 Q-16 -5 -64 -18",
					"M-45 -30 Q-14 -57 14 -35 T40 12 Q23 56 -18 36 T-45 -30",
					"M-64 -25 Q-25 -5 3 -8 T64 19 Q33 1 5 5 T-64 -25",
				][index % 3],
				fill: "#edffff",
				opacity: index % 3 === 1 ? 0.12 : 0.46,
			}),
			shape("path", {
				d: "M-42 -46 C-20 -37 2 -46 13 -20 S4 33 37 45 Q-3 32 -2 0 T-42 -46",
				fill: "#fcffff",
				opacity: index % 3 === 2 ? 0.04 : 0.19,
			}),
			shape("path", {
				d: "M-50 37 Q-8 73 43 41",
				stroke: color,
				fill: "none",
				"stroke-width": 4,
				opacity: 0.6,
			}),
			shape("path", {
				d: "M-74 -47 A88 88 0 0 1 19 -86",
				stroke: "#fffaff",
				"stroke-width": 3,
				opacity: 0.49,
				fill: "none",
			}),
			shape("ellipse", {
				cx: -53,
				cy: -62,
				rx: 35,
				ry: 21,
				transform: "rotate(-38 -53 -62)",
				fill: "url(#pearl)",
			}),
			shape("ellipse", {
				cx: -50,
				cy: -65,
				rx: 9,
				ry: 7,
				fill: "#ffffff",
				opacity: 0.9,
			}),
			shape("ellipse", {
				cx: -34,
				cy: -74,
				rx: 4,
				ry: 4,
				fill: "#ffffff",
				opacity: 0.8,
			}),
			shape("ellipse", {
				cx: 43,
				cy: 77,
				rx: 28,
				ry: 8,
				transform: "rotate(-31 43 77)",
				fill: "url(#pearl)",
				opacity: 0.58,
			}),
		);
		defs.append(orb);
	}
	svg.append(defs);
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
	const peak = Math.max(0.01, ...items.map((t) => t.strength));
	for (const topic of items) {
		const r = 28 + 55 * Math.sqrt(topic.strength / peak);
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

export function atlas(topics: Topic[]) {
	const box = document.createElement("div");
	if (!topics.length) {
		box.textContent =
			"No recurring subjects yet. A topic needs three distinct English videos across two or more days.";
		return box;
	}
	const picker = document.createElement("select");
	picker.ariaLabel = "Focus an interest";
	picker.add(new Option("Your strongest interests", ""));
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
	tools.append(legend, back);
	box.append(picker, svg, tools, info, trend);
	const roots = topics.filter((t) => t.featured !== false);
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
		info.textContent = `${t.label} · ${t.videos ?? t.support} videos${days}${recent}`;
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
		const visible = active ? [active] : roots.length ? roots : topics;
		back.disabled = !active;
		legend.textContent = active
			? "Select a smaller cell for details."
			: "Size reflects recent activity.";
		info.textContent =
			"Select a subject. Smaller cells show recurring subtopics, artists or channels.";
		trend.replaceChildren();
		if (active) describe(active.children?.[child] ?? active);
		svg.replaceChildren();
		glass(svg);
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
			const max = Math.floor(width / (size * 0.56));
			if (text.length > max && max >= 4)
				node.textContent = `${text.slice(0, max - 1).trimEnd()}…`;
		}
		function hit(
			g: SVGGElement,
			t: Topic,
			x: number,
			y: number,
			r: number,
			key: string,
			color: string,
		) {
			const c = shape("circle", {
				cx: x,
				cy: y,
				r,
				fill: "url(#shell)",
				role: "button",
				tabindex: 0,
				"aria-label": t.label,
				"aria-pressed": String(key === selected),
			});
			c.style.stroke = color;
			const title = shape("title", {});
			title.textContent = t.label;
			c.append(title);
			function choose() {
				picker.value = key;
				paint();
				svg
					.querySelector<SVGCircleElement>("circle[aria-pressed=true]")
					?.focus({ preventScroll: true });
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
		for (const disc of pack(visible, 342, 288)) {
			const t = disc.topic;
			const i = topics.indexOf(t),
				tint = i % palette.length,
				color = palette[tint];
			const x = 185 + disc.x,
				y = 158 + disc.y,
				r = disc.r;
			const group = shape("g", { class: "family" });
			svg.append(group);
			group.append(
				shape("ellipse", {
					cx: x,
					cy: y,
					rx: r * 1.3,
					ry: r * 1.3,
					fill: `url(#bloom-${tint})`,
					"pointer-events": "none",
				}),
			);
			hit(group, t, x, y, r, String(i), color);
			const children = t.children ?? [];
			if (!children.length) {
				group.append(
					shape("use", {
						href: `#orb-${tint}`,
						transform: `translate(${x} ${y}) scale(${r / 100})`,
					}),
				);
			} else {
				group.append(
					shape("ellipse", {
						cx: x,
						cy: y,
						rx: r * 0.88,
						ry: r * 0.88,
						fill: color,
						opacity: 0.12,
						"pointer-events": "none",
					}),
				);
			}
			const font = active ? 18 : Math.max(11, Math.min(16, r * 0.22));
			const words = t.label.split(" ");
			const lines =
				words.length === 2 && t.label.length * font * 0.56 > r * 1.35
					? words
					: [t.label];
			const baseline = y - (children.length ? r * 0.46 : 0);
			for (const [k, s] of lines.entries()) {
				label(
					group,
					s,
					x,
					baseline + (k - (lines.length - 1) / 2) * (font + 1),
					1.53 * r,
					font,
				);
			}
			if (!children.length) continue;
			const inner = pack(children, r * 1.32, r * 0.83);
			for (const [j, d] of inner.entries()) {
				const cx = x + d.x,
					cy = y + r * 0.19 + d.y;
				const cr = Math.min(d.r, r * 0.32);
				const g = shape("g", { class: "satellite" });
				group.append(g);
				hit(g, d.topic, cx, cy, cr, `${i}.${j}`, color);
				g.append(
					shape("use", {
						href: `#orb-${tint}`,
						transform: `translate(${cx} ${cy}) scale(${cr / 100})`,
					}),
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
