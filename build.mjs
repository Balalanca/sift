import { cp } from "node:fs/promises";
import { build } from "esbuild";

await cp("extension/public", "extension/dist", { recursive: true });
await build({
	entryPoints: [
		"extension/src/popup.ts",
		"extension/src/background.ts",
		"extension/src/content.ts",
	],
	outdir: "extension/dist",
	bundle: true,
	target: "chrome116",
});
await build({
	entryPoints: ["gateway/src/index.ts"],
	outfile: "gateway/dist/index.mjs",
	format: "esm",
	bundle: true,
});
