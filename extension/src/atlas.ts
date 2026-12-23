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
export function atlas(topics: Topic[]) {
	const box = document.createElement("div");
	const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
	svg.classList.add("map");
	const info = document.createElement("p");
	info.textContent =
		"Select a cell for details. Drag to pan and scroll to zoom.";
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
	const scale = Math.sqrt(Math.max(0.001, ...topics.map((t) => t.strength)));
	const nodes = topics.map((t, i) => ({
		...t,
		x: 185 + Math.cos(i * 2.4) * 24 * Math.sqrt(i),
		y: 158 + Math.sin(i * 2.4) * 24 * Math.sqrt(i),
		r: Math.max(9, (Math.sqrt(t.strength) / scale) * 38),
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
			x: 185 + Math.cos(angle) * radius,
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

				const gap = d - n.r - m.r - 10;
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
		(right - left + 32) / 370,
		(bottom - top + 32) / 316,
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
		svg.querySelectorAll("text").forEach((el, i) => {
			el.style.fontSize = `${12 * zoom}px`;
			el.style.strokeWidth = `${3 * zoom}px`;
			el.setAttribute("y", String(nodes[i].y + 4 * zoom));
			el.style.display =
				nodes[i].r / zoom < 14 && nodes.length > 9 ? "none" : "";
		});
	};
	const intro = info.textContent;
	const tools = document.createElement("div");
	tools.className = "map-tools";
	const legend = document.createElement("small");
	legend.textContent =
		"Size shows strength · Colour groups interests · Dim cells are dormant";
	const control = (name: string, text: string, activate: () => void) => {
		const button = document.createElement("button");
		button.ariaLabel = name;
		button.textContent = text;
		button.onclick = activate;
		tools.append(button);
	};
	control("Zoom out", "−", () => {
		zoom = Math.min(8, zoom * 1.25);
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
			svg.querySelectorAll("circle").forEach((el) => {
				el.style.opacity = "";
				el.removeAttribute("aria-pressed");
			});
		} else {
			const i = Number(picker.value);
			x = nodes[i].x;
			y = nodes[i].y;
			zoom = 0.72;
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
				zoom = Math.min(8, zoom * 1.25);
				break;
			default:
				return;
		}
		e.preventDefault();
		view();
	};
	svg.onwheel = (e) => {
		e.preventDefault();
		zoom = Math.max(0.35, Math.min(8, zoom * Math.exp(e.deltaY * 0.001)));
		view();
	};
	svg.onpointerdown = (e) => {
		if (e.target === svg) svg.setPointerCapture(e.pointerId);
	};
	svg.onpointermove = (e) => {
		if (svg.hasPointerCapture(e.pointerId)) {
			x -= e.movementX * zoom;
			y -= e.movementY * zoom;
			view();
		}
	};
	for (const edge of edges) {
		const n = nodes[Math.floor(edge / nodes.length)];
		const j = edge % nodes.length;
		const l = document.createElementNS(svg.namespaceURI, "line");
		for (const [k, v] of Object.entries({
			x1: n.x,
			y1: n.y,
			x2: nodes[j].x,
			y2: nodes[j].y,
			stroke: "#68998c",
		}))
			l.setAttribute(k, String(v));
		svg.append(l);
	}
	for (const [index, n] of nodes.entries()) {
		picker.add(new Option(`${n.label} · ${n.state}`, String(index)));
		const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
		for (const [k, v] of Object.entries({
			cx: n.x,
			cy: n.y,
			r: n.r,
			fill: `hsl(${(n.group * 137.5) % 360} 65% 70%)`,
			opacity: n.state === "Dormant" ? 0.52 : 0.94,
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
				el.style.opacity =
					nodes[i].group === n.group || edges.has(key(index, i)) ? "1" : ".24";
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
		svg.append(c, label);
	}
	view();
	return box;
}
