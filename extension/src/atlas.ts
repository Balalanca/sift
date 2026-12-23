export type Topic = {
	label: string;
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

export function atlas(topics: Topic[]) {
	const size = 12;
	if (topics.length <= size) return drawMap(topics);
	const root = document.createElement("section");
	const controls = document.createElement("div");
	controls.className = "atlas-pages row";
	const previous = document.createElement("button"),
		next = document.createElement("button");
	previous.textContent = "Previous";
	next.textContent = "Next";
	const count = document.createElement("strong");
	count.role = "status";
	controls.append(previous, count, next);
	const viewport = document.createElement("div");
	root.append(controls, viewport);
	const score = (t: Topic) =>
		t.strength *
		(t.state === "Provisional" ? 0.25 : t.state === "Dormant" ? 0.65 : 1) *
		(t.label === "Other" ? 0.05 : 1);
	const order = topics
		.map((_, i) => i)
		.sort((a, b) => score(topics[b]) - score(topics[a]));
	let start = 0;
	function page(focus?: number) {
		const ids = order.slice(start, start + size);
		const subset = ids.map((i) => ({
			...topics[i],
			links: topics[i].links.map((j) => ids.indexOf(j)).filter((j) => j >= 0),
		}));
		const map = drawMap(subset);
		const select = map.querySelector("select");
		if (select) {
			select.options[0].text = "Find any interest";
			for (const i of order)
				if (!ids.includes(i))
					select.add(
						new Option(`${topics[i].label} · ${topics[i].state}`, `jump-${i}`),
					);
			select.addEventListener(
				"change",
				(e) => {
					if (!select.value.startsWith("jump-")) return;
					e.stopImmediatePropagation();
					const i = Number(select.value.slice(5));
					start = Math.floor(order.indexOf(i) / size) * size;
					page(i);
				},
				true,
			);
			if (focus !== undefined) {
				select.value = String(ids.indexOf(focus));
				select.dispatchEvent(new Event("change"));
				select.focus();
			}
		}
		count.textContent = `${start + 1}–${start + ids.length} of ${topics.length}`;
		previous.disabled = start === 0;
		next.disabled = start + size >= topics.length;
		viewport.replaceChildren(map);
	}
	previous.onclick = () => {
		start = Math.max(0, start - size);
		page();
	};
	next.onclick = () => {
		start += size;
		page();
	};
	page();
	return root;
}

function drawMap(topics: Topic[]) {
	const box = document.createElement("div");
	const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
	svg.classList.add("map");
	const info = document.createElement("p");
	info.textContent =
		"Select a cell for details. Drag to pan. Use + or − to zoom.";
	const picker = document.createElement("select");
	picker.ariaLabel = "Focus an interest";
	picker.add(new Option("All interests · reset view", ""));
	const trend = document.createElement("div");
	trend.className = "trend";
	info.setAttribute("aria-live", "polite");
	box.append(picker, svg, info, trend);
	if (!topics.length) {
		box.textContent = "Import watch history to map your interests.";
		return box;
	}
	glass(svg);
	const scale = Math.sqrt(Math.max(0.001, ...topics.map((t) => t.strength)));
	const nodes = topics.map((t, i) => ({
		...t,
		x: 185 + Math.cos(i * 2.4) * 24 * Math.sqrt(i),
		y: 158 + Math.sin(i * 2.4) * 24 * Math.sqrt(i),
		r: Math.max(16, (Math.sqrt(t.strength) / scale) * 38),
		group: t.community ?? i,
	}));
	const edges = new Set<number>();
	const key = (a: number, b: number) =>
		Math.min(a, b) * nodes.length + Math.max(a, b);
	for (const [i, n] of nodes.entries())
		for (const j of n.links) if (nodes[j] && j !== i) edges.add(key(i, j));
	const related = nodes.map((n, i) =>
		nodes
			.slice(0, i)
			.map((m, j) => n.group === m.group || edges.has(key(i, j))),
	);
	const families = [...new Set(nodes.map((n) => n.group))];
	const anchors = nodes.map((n) => {
		const i = families.indexOf(n.group);
		const angle = 2.4 * i;
		const radius = families.length === 1 ? 0 : 54 * Math.sqrt(i + 1);
		return {
			x: 185 + Math.cos(angle) * radius * 1.65,
			y: 158 + Math.sin(angle) * radius * 0.82,
		};
	});
	for (let step = 0; step < 110; step++) {
		// Let collision separation finish without competing attractions.
		const pull = Math.min(1, Math.max(0, (86 - step) / 26));
		for (const [i, n] of nodes.entries()) {
			n.x += (anchors[i].x - n.x) * 0.06 * pull;
			n.y += (anchors[i].y - n.y) * 0.06 * pull;
			for (let j = 0; j < i; j++) {
				const m = nodes[j];
				const dx = n.x - m.x,
					dy = n.y - m.y,
					d = Math.hypot(dx, dy) || 1;

				const gap = d - n.r - m.r - (nodes.length <= 24 ? 26 : 14);
				const force =
					gap < 0 ? gap * 0.49 : pull * (related[i][j] ? gap * 0.075 : -16 / d);
				n.x -= (dx / d) * force;
				n.y -= (dy / d) * force;
				m.x += (dx / d) * force;
				m.y += (dy / d) * force;
			}
		}
	}
	const left = Math.min(...nodes.map((n) => n.x - n.r));
	const right = Math.max(...nodes.map((n) => n.x + n.r));
	const top = Math.min(...nodes.map((n) => n.y - n.r));
	const bottom = Math.max(...nodes.map((n) => n.y + n.r));
	const homeX = (left + right) / 2,
		homeY = (top + bottom) / 2;
	let zoom = Math.max(
		0.62,
		(right - left + 52) / 370,
		(bottom - top + 54) / 316,
	);
	let x = homeX,
		y = homeY;
	const fit = zoom;
	let labelZoom = 0;
	const view = () => {
		svg.setAttribute(
			"viewBox",
			[x - 185 * zoom, y - 158 * zoom, 370 * zoom, 316 * zoom].join(" "),
		);
		if (labelZoom === zoom) return;
		labelZoom = zoom;
		const labels: { x: number; y: number; w: number }[] = [];
		svg.querySelectorAll("text").forEach((el, i) => {
			el.style.fontSize = `${11.8 * zoom}px`;
			el.style.strokeWidth = `${3 * zoom}px`;
			el.style.display = "none";
			const n = nodes[i];
			if (n.r / zoom < 14 && nodes.length > 14) return;
			const w = ((el.textContent?.length ?? 0) * 3.65 + 2) * zoom;
			const h = 7 * zoom;
			const offset = n.r + 11 * zoom;
			for (const [cx, cy] of [
				[n.x, n.y + offset],
				[n.x, n.y - offset],
				[n.x + n.r + w + 4 * zoom, n.y],
				[n.x - n.r - w - 4 * zoom, n.y],
			]) {
				if (
					zoom === fit &&
					(Math.abs(cx - x) + w > 185 * zoom ||
						Math.abs(cy - y) + h > 158 * zoom)
				)
					continue;
				if (
					labels.some(
						(l) => Math.abs(l.x - cx) < l.w + w && Math.abs(l.y - cy) < 2 * h,
					)
				)
					continue;
				if (
					nodes.some(
						(m) =>
							Math.hypot(
								Math.max(0, Math.abs(m.x - cx) - w),
								Math.max(0, Math.abs(m.y - cy) - h),
							) <
							m.r + zoom,
					)
				)
					continue;
				labels.push({ x: cx, y: cy, w });
				el.setAttribute("x", String(cx));
				el.setAttribute("y", String(cy + 4 * zoom));
				el.style.display = "";
				break;
			}
		});
	};
	const intro = info.textContent;
	const tools = document.createElement("div");
	tools.className = "map-tools";
	const legend = document.createElement("small");
	legend.textContent = "Larger cells are stronger interests";
	const control = (name: string, text: string, activate: () => void) => {
		const button = document.createElement("button");
		button.ariaLabel = name;
		button.textContent = text;
		button.onclick = activate;
		tools.append(button);
	};
	control("Zoom out", "−", () => {
		zoom = Math.min(fit * 1.35, zoom * 1.25);
		view();
	});
	control("Zoom in", "+", () => {
		zoom = Math.max(0.35, zoom * 0.8);
		view();
	});
	const reset = () => {
		picker.value = "";
		picker.dispatchEvent(new Event("change"));
	};
	control("Reset interest map", "Reset", reset);
	tools.prepend(legend);
	svg.after(tools);
	const focusTopic: Array<() => void> = [];

	picker.onchange = () => {
		if (!picker.value) {
			x = homeX;
			y = homeY;
			zoom = fit;
			info.textContent = intro;
			trend.replaceChildren();
			svg.querySelectorAll("line").forEach((l) => {
				l.classList.remove("lit", "muted");
			});
			svg.querySelectorAll("circle").forEach((el) => {
				el.parentElement?.classList.remove("muted");
				el.setAttribute("aria-pressed", "false");
			});
		} else {
			const i = Number(picker.value);
			x = nodes[i].x;
			y = nodes[i].y;
			zoom = Math.min(fit, 0.82);
			focusTopic[i]();
		}
		view();
	};
	svg.tabIndex = 0;
	svg.ariaLabel = "Interest map. Use arrows to pan, plus and minus to zoom.";
	svg.onkeydown = (e) => {
		switch (e.key) {
			case "Escape":
			case "Home":
				reset();
				e.preventDefault();
				return;
			case "ArrowRight":
				x += 20 * zoom;
				break;
			case "ArrowLeft":
				x -= 20 * zoom;
				break;
			case "ArrowUp":
				y -= 20 * zoom;
				break;
			case "ArrowDown":
				y += 20 * zoom;
				break;
			case "+":
			case "=":
				zoom = Math.max(0.35, zoom * 0.8);
				break;
			case "-":
				zoom = Math.min(fit * 1.35, zoom * 1.25);
				break;
			default:
				return;
		}
		e.preventDefault();
		view();
	};
	svg.onwheel = (e) => {
		if (!e.altKey) return;
		e.preventDefault();
		zoom = Math.max(
			0.35,
			Math.min(fit * 1.35, zoom * Math.exp(e.deltaY * 0.001)),
		);
		view();
	};
	svg.onpointerdown = (e) => {
		if (e.target === svg) svg.setPointerCapture(e.pointerId);
	};
	svg.onpointermove = (e) => {
		if (svg.hasPointerCapture(e.pointerId)) {
			const factor = (370 * zoom) / svg.getBoundingClientRect().width;
			x -= e.movementX * factor;
			y -= e.movementY * factor;
			view();
		}
	};
	for (const edge of edges) {
		const n = nodes[Math.floor(edge / nodes.length)];
		const j = edge % nodes.length;
		const l = shape("line", {});
		const distance = Math.hypot(nodes[j].x - n.x, nodes[j].y - n.y) || 1;
		const dx = (nodes[j].x - n.x) / distance,
			dy = (nodes[j].y - n.y) / distance;
		l.setAttribute("data-from", String(Math.floor(edge / nodes.length)));
		l.setAttribute("data-to", String(j));
		for (const [k, v] of Object.entries({
			x1: n.x + dx * n.r,
			y1: n.y + dy * n.r,
			x2: nodes[j].x - dx * nodes[j].r,
			y2: nodes[j].y - dy * nodes[j].r,
		}))
			l.setAttribute(k, String(v));
		const color =
			n.group === nodes[j].group
				? palette[families.indexOf(n.group) % palette.length]
				: "#efb76d";
		l.style.setProperty("--strand", color);
		const tube = shape("g", { class: "tube" });
		for (const name of ["outer", "inner", "signal"]) {
			const strand = l.cloneNode(false) as SVGLineElement;
			strand.classList.add(name);
			tube.append(strand);
		}
		svg.append(tube);
	}
	for (const [index, n] of nodes.entries()) {
		picker.add(new Option(`${n.label} · ${n.state}`, String(index)));
		const cell = document.createElementNS("http://www.w3.org/2000/svg", "g");
		const tint = families.indexOf(n.group) % palette.length;
		cell.style.setProperty("--tint", palette[tint]);
		cell.classList.add("cell");
		if (n.state === "Dormant") cell.classList.add("dormant");
		const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
		for (const [k, v] of Object.entries({
			cx: n.x,
			cy: n.y,
			r: n.r,
			fill: "url(#shell)",
			"aria-pressed": "false",
			tabindex: 0,
			role: "button",
			"aria-label": n.label,
		}))
			c.setAttribute(k, String(v));
		const hint = document.createElementNS(svg.namespaceURI, "title");
		hint.textContent = `${n.label} · ${n.state} · Strength ${n.strength.toFixed(2)}`;
		c.append(hint);
		const highlight = () => {
			picker.value = String(index);
			trend.replaceChildren();
			const months = Object.entries(n.months ?? {}).slice(-24);
			const peak = Math.max(1, ...months.map(([, v]) => v));
			for (const [month, count] of months) {
				const bar = document.createElement("span");
				bar.style.height = `${Math.max(3, (36 * count) / peak)}px`;
				bar.title = `${month} · ${count} views`;
				bar.ariaLabel = bar.title;
				bar.role = "img";
				trend.append(bar);
			}
			info.textContent = [
				n.label,
				n.state,
				n.support ? `${n.support} modelled views` : "From your feedback",
				`Strength ${n.strength.toFixed(2)}`,
				n.parent ? `Group ${n.parent}` : "",
				months.length
					? `${months[0][0]} – ${months.at(-1)?.[0]} · Views by active month`
					: "",
			]
				.filter(Boolean)
				.join(" · ");
			svg.querySelectorAll("circle").forEach((el, i) => {
				el.setAttribute("aria-pressed", String(i === index));
				el.parentElement?.classList.toggle(
					"muted",
					nodes[i].group !== n.group && !edges.has(key(index, i)),
				);
			});
			svg.querySelectorAll("line").forEach((l) => {
				const active =
					l.dataset.from === String(index) || l.dataset.to === String(index);
				l.classList.toggle("lit", active);
				l.classList.toggle("muted", !active);
			});
		};
		focusTopic.push(highlight);
		c.onfocus = c.onclick = highlight;
		c.onkeydown = (e) => {
			if (e.key === "Enter" || e.key === " ") {
				e.preventDefault();
				highlight();
			}
		};
		const label = document.createElementNS(svg.namespaceURI, "text");
		label.setAttribute("x", String(n.x));
		label.setAttribute("y", String(n.y + 4));
		label.setAttribute("text-anchor", "middle");
		label.textContent = n.label
			.split(" · ")[0]
			.slice(0, Math.min(12, Math.ceil(n.r / 3) + 2));
		const ring = document.createElementNS(svg.namespaceURI, "ellipse");
		ring.setAttribute("cx", String(n.x));
		ring.setAttribute("cy", String(n.y));
		ring.setAttribute("rx", String(n.r + 4));
		ring.setAttribute("ry", String(n.r + 4));
		ring.setAttribute("pathLength", "100");
		const art = shape("use", {
			href: `#orb-${tint}`,
			transform: `translate(${n.x} ${n.y}) scale(${n.r / 100})`,
			"aria-hidden": "true",
		});
		cell.append(c, ring, art, label);
		svg.append(cell);
	}
	view();
	return box;
}
