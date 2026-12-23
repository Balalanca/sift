const base = "http://127.0.0.1:49321/";
let token = "";
export async function call<T = unknown>(
	path: string,
	body: unknown = {},
	retry = true,
): Promise<T> {
	if (!token)
		token = (
			await (
				await fetch(`${base}session`, {
					method: "POST",
					body: "{}",
					redirect: "error",
				})
			).json()
		).token;
	const headers = new Headers({ Authorization: `Bearer ${token}` });
	if (!(body instanceof FormData))
		headers.set("Content-Type", "application/json");
	const response = await fetch(base + path, {
		method: "POST",
		headers,
		redirect: "error",
		body: body instanceof FormData ? body : JSON.stringify(body),
	});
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
