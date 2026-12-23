type Anchor = { x: number; y: number; r: number };

// Each center moves inside a small disc around its original packed position.
export function drift(anchors: Anchor[]) {
	const bodies = anchors.map(({ x, y, r }, i) => {
		const angle = i * 2.39996 + 0.38;
		const speed = 1.7 + ((i * 0.73) % 1.1);
		return {
			x,
			y,
			r,
			limit: Math.min(7, r * 0.22),
			dx: 0,
			dy: 0,
			vx: speed * Math.cos(angle),
			vy: speed * Math.sin(angle),
			speed,
		};
	});
	type Body = (typeof bodies)[number];
	const pairs: [Body, Body, number][] = [];
	for (const [i, a] of bodies.entries()) {
		for (const b of bodies.slice(0, i)) {
			const gap = Math.hypot(a.x - b.x, a.y - b.y) - a.r - b.r;
			const contact = a.r + b.r + Math.min(1, gap * 0.35);
			if (gap <= a.limit + b.limit + 1) pairs.push([a, b, contact]);
		}
	}
	function confine(a: Body) {
		const d = Math.hypot(a.dx, a.dy);
		if (d <= a.limit) return;
		const nx = a.dx / d,
			ny = a.dy / d;
		a.dx = nx * a.limit;
		a.dy = ny * a.limit;
		const outward = Math.max(0, a.vx * nx + a.vy * ny);
		a.vx -= 1.85 * outward * nx;
		a.vy -= 1.85 * outward * ny;
	}
	function step(dt: number) {
		for (const [i, a] of bodies.entries()) {
			// A weak spring bends the paths. Slowly restore speed lost in collisions.
			const speed = Math.hypot(a.vx, a.vy);
			const gain = (a.speed - speed) * dt * 0.42;
			const angle = i * 2.39996;
			a.vx +=
				gain * (speed ? a.vx / speed : Math.cos(angle)) - 0.052 * a.dx * dt;
			a.vy +=
				gain * (speed ? a.vy / speed : Math.sin(angle)) - 0.052 * a.dy * dt;
			a.dx += dt * a.vx;
			a.dy += dt * a.vy;
			confine(a);
		}
		for (let pass = 0; pass < 8; pass++) {
			let touching = false;
			for (const [a, b, contact] of pairs) {
				const x = a.x - b.x + a.dx - b.dx,
					y = a.y - b.y + a.dy - b.dy;
				if (x * x + y * y >= contact * contact) continue;
				touching = true;
				const d = Math.hypot(x, y),
					nx = x / d,
					ny = y / d;
				// Larger bubbles yield less. Preserve sideways motion at glancing contacts.
				const share = b.r / (a.r + b.r);
				const overlap = contact - d;
				const impulse =
					-1.82 * Math.min(0, (a.vx - b.vx) * nx + (a.vy - b.vy) * ny);
				a.dx += nx * overlap * share;
				a.dy += ny * overlap * share;
				b.dx -= nx * overlap * (1 - share);
				b.dy -= ny * overlap * (1 - share);
				a.vx += nx * impulse * share;
				a.vy += ny * impulse * share;
				b.vx -= nx * impulse * (1 - share);
				b.vy -= ny * impulse * (1 - share);
				confine(a);
				confine(b);
			}
			if (!touching) break;
		}
	}
	return { bodies, step };
}
