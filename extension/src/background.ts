import { call, wake } from "./api";

chrome.runtime.onMessage.addListener((message, sender, reply) => {
	if (
		sender.id === chrome.runtime.id &&
		sender.url?.startsWith(chrome.runtime.getURL("popup.html")) &&
		message.kind === "wake"
	) {
		wake();
		reply(true);
		return false;
	}
	if (
		sender.id !== chrome.runtime.id ||
		!sender.url?.startsWith("https://www.youtube.com/") ||
		!["worth", "reject", "more", "less", "block", "undo"].includes(message.kind)
	)
		return false;
	call("action", { ...message, source: "youtube" }).then(
		() => reply(true),
		() => reply(false),
	);
	return true;
});
