import type { Topic } from "./atlas";

export type Idea = { topic: string; reason: string };

// Only aggregate labels. Single-video and feedback-only cells may contain title fragments.
export function ideas(interests: Topic[], round: number): Idea[] {
	const cells = interests
		.filter(
			(t) =>
				t.support >= 2 && t.state !== "Provisional" && t.state !== "Temporary",
		)
		.map((t) => ({ ...t, term: t.label.split(" · ")[0].trim() }))
		.filter((t) => /^[\p{L}\p{M}][\p{L}\p{M} '&-]{1,40}$/u.test(t.term));
	const output: Idea[] = [];
	const seen = new Set<string>();
	const add = (topic: string, reason: string) => {
		if (!topic || topic.length > 64 || seen.has(topic.toLowerCase())) return;
		output.push({ topic, reason });
		seen.add(topic.toLowerCase());
	};
	const pick = (group: typeof cells) => group[round % group.length];
	for (const [state, reason] of [
		["Established", "Go deeper"],
		["Emerging", "Growing interest"],
		["Dormant", "Revisit"],
	]) {
		const group = cells.filter((c) => c.state === state);
		if (group.length) add(pick(group).term, reason);
	}
	if (cells.length) {
		const first = pick(cells);
		const second =
			cells.find(
				(c) => c.term !== first.term && c.community !== first.community,
			) ?? cells.find((c) => c.term !== first.term);
		if (second) add(`${first.term} ${second.term}`, "Connect interests");
		const formats = [
			"documentary",
			"interview",
			"workshop",
			"behind the scenes",
		];
		add(
			`${first.term} ${formats[round % formats.length]}`,
			"Try another format",
		);
	}
	return output;
}
