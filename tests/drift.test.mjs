import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";

const result = await build({
	entryPoints: ["extension/src/drift.ts"],
	write: false,
	format: "esm",
});
const { drift } = await import(
	"data:text/javascript;base64," +
		Buffer.from(result.outputFiles[0].contents).toString("base64")
);

test("Bubbles deflect at contact and remain inside their individual ranges", () => {
	const {
		bodies: [a, b],
		step,
	} = drift([
		{ x: 0, y: 0, r: 40 },
		{ x: 66, y: 0, r: 20 },
	]);
	a.vx = 2;
	b.vx = -2;
	a.vy = b.vy = 0;
	let bounced = false;
	for (let i = 0; i < 240; i++) {
		step(1 / 60);
		assert.ok(66 + b.dx - a.dx >= 60);
		if (a.dx - b.dx > 4.8 && b.vx > 0) bounced = true;
	}
	assert.ok(bounced);
});
test("A crowded group stays separated during two minutes of motion", () => {
	const { bodies, step } = drift(
		Array.from({ length: 36 }, (_, i) => ({
			x: (i % 6) * 42,
			y: Math.floor(i / 6) * 42,
			r: 20,
		})),
	);
	for (let k = 0; k < 3600; k++) {
		step(1 / 30);
		for (const [i, a] of bodies.entries()) {
			assert.ok(Math.hypot(a.dx, a.dy) <= a.limit + 1e-6);
			for (let j = 0; j < i; j++) {
				const b = bodies[j];
				assert.ok(
					Math.hypot(a.x - b.x + a.dx - b.dx, a.y - b.y + a.dy - b.dy) >= 40,
				);
			}
		}
	}
});
