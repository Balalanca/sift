// Build an offline preview from the extension sources, with no network or access to the profile.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { build } from "esbuild";

const read = (name) => readFile(`extension/public/${name}`, "utf8");
const out = await build({
	entryPoints: ["extension/src/popup.ts"],
	write: false,
	bundle: true,
	minify: true,
	target: "chrome116",
	plugins: [
		{
			name: "sample-only",
			setup(builder) {
				builder.onResolve({ filter: /^\.\/api$/ }, () => ({
					path: resolve("tests/preview-api.mjs"),
				}));
				builder.onLoad({ filter: /popup\.ts$/ }, async ({ path }) => ({
					loader: "ts",
					contents: (await readFile(path, "utf8"))
						.replace(/img.src = [^;]+;/, "")
						.replaceAll("●  Ready", "●  Offline sample")
						.replace(
							'logo.src = "youtube.png"',
							`logo.src="data:image/png;base64,${(await readFile("extension/public/youtube.png")).toString("base64")}"`,
						)
						.replace(
							'location.search === "?import" ? "Settings" : "Discover"',
							'"Atlas"',
						)
						.replaceAll('location.search === "?youtube"', "false")
						.replace("window.scrollTo(0, 0);", "")
						.replace("if (!standalone)", "if (false)")
						.replace(
							'send.type = "submit";',
							'send.type="submit";send.disabled=true;consent.disabled=true;',
						)
						.replace("if (busy || !consent.checked) return;", "return;"),
				}));
			},
		},
	],
});
const js = out.outputFiles[0].text;
if (/\bfetch\(|XMLHttpRequest|i\.ytimg\.com/.test(js))
	throw Error("Unexpected network adapter");
const html = (await read("popup.html"))
	.split(/<body\b[^>]*>/)[1]
	.split("<footer>")[0];
const css = (await read("popup.css"))
	.replace(/\bbody\b/g, ".surface")
	.replaceAll("cursor: pointer;", "cursor: var(--cursor-interaction, auto);");
const fragment = [
	'<div id="sift-sample" class="viz-dotted-background"><template>',
	"<style>",
	css,
	".surface{width:min(400px,100%);margin:auto;border-radius:16px;overflow:hidden} button,input,select{font-family:inherit} [hidden]{display:none!important} a{cursor:default!important} .surface section{overflow-wrap:anywhere} .surface header{padding-right:22px} .surface main{min-height:0} .surface h1{font-weight:400} </style>",
	'<div class="surface">',
	html,
	"</div></template></div>",
	'<script>(()=>{const host=document.getElementById("sift-sample");const scope=host.attachShadow({mode:"open"});scope.append(host.querySelector("template").content.cloneNode(true));const real=window.document;const local={body:scope.querySelector(".surface"),querySelector:s=>scope.querySelector(s),querySelectorAll:s=>scope.querySelectorAll(s),createElement:real.createElement.bind(real),createElementNS:real.createElementNS.bind(real)};',
	'function lock(){for(const el of scope.querySelectorAll("input[type=file],button")){if(el.type==="file"||["Delete data","Export","Rebuild","Search public links","Check now"].includes(el.textContent))el.disabled=true;}for(const a of scope.querySelectorAll("a[href]"))a.removeAttribute("href");}new MutationObserver(lock).observe(scope,{childList:true,subtree:true});',
	"(function(document){",
	js,
	"})(local);})();</script>",
].join(String.fromCharCode(10));
await mkdir("artifacts", { recursive: true });
await writeFile("artifacts/sift-preview.html", fragment);
