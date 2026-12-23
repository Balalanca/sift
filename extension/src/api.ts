const base = "http://127.0.0.1:49321/";
let token = "";
let lastUse = 0;
let host: chrome.runtime.Port | undefined;
export function wake() {
	if (host) return;
	const port = chrome.runtime.connectNative("app.sift.engine");
	host = port;
	port.onDisconnect.addListener(() => {
		void chrome.runtime.lastError;
		if (host === port) host = undefined;
	});
}
async function session() {
	const connect = async (timeout = 2500) => {
		const response = await fetch(base + "session", {
			method: "POST",
			body: "{}",
			redirect: "error",
			signal: AbortSignal.timeout(timeout),
		});
		if (!response.ok) throw new TypeError("Engine unavailable");
		return (await response.json()).token as string;
	};
	try {
		return await connect();
	} catch {
		if (typeof chrome === "undefined" || !chrome.runtime?.id)
			throw new TypeError();
		if (typeof document === "undefined") wake();
		else await chrome.runtime.sendMessage({ kind: "wake" });
		const deadline = Date.now() + 12000;
		while (Date.now() < deadline) {
			await new Promise((resolve) => setTimeout(resolve, 250));
			try {
				return await connect(650);
			} catch {
				/* Wait for the loopback listener. */
			}
		}
		throw new TypeError("Local engine unavailable");
	}
}
export async function call<T = unknown>(
	path: string,
	body: unknown = {},
	retry = true,
): Promise<T> {
	if (!token || Date.now() - lastUse > 90000) token = await session();
	lastUse = Date.now();
	const headers = new Headers({ Authorization: `Bearer ${token}` });
	if (!(body instanceof FormData))
		headers.set("Content-Type", "application/json");
	let response: Response;
	try {
		response = await fetch(base + path, {
			method: "POST",
			headers,
			// A stalled initial read must eventually offer a retry. Mutations
			// and imports have their own lifetimes and must not be replayed.
			signal: path === "state" ? AbortSignal.timeout(20000) : undefined,
			redirect: "error",
			body: body instanceof FormData ? body : JSON.stringify(body),
		});
	} catch (error) {
		token = "";
		// Never replay a mutation if the connection failed after dispatch.
		if (
			path === "state" &&
			error instanceof Error &&
			error.name === "TimeoutError"
		)
			throw new TypeError("Engine did not respond");
		if (retry && ["state", "progress"].includes(path))
			return call(path, body, false);
		throw error;
	}
	if (response.status === 401 && retry) {
		token = "";
		return await call(path, body, false);
	}
	const data = await response.json();
	if (!response.ok)
		throw Error(
			typeof data.detail === "string"
				? data.detail
				: "Sift couldn't process that request.",
		);
	return data;
}
