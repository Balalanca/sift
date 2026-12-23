// Rasterize the popup mark for the browser toolbar. No remote assets.
import { readFile, writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const markup = await readFile("extension/public/popup.html", "utf8");
const mark = markup.match(/<svg[^>]*>.*?<\/svg>/)?.[0];
if (!mark) throw Error("Missing Sift mark");
const browser = await chromium.launch({ channel: "chromium", headless: true });
try {
	const page = await browser.newPage({ viewport: { width: 128, height: 128 } });
	await page.setContent(
		"<style>body{margin:0;display:grid;place-items:center;background:#073d32;height:128px;border-radius:26px}svg{width:102px;height:102px;stroke-width:2.1}</style>" +
			mark,
	);
	await writeFile(
		"extension/public/sift.png",
		await page.screenshot({ omitBackground: true }),
	);
} finally {
	await browser.close();
}
