// A 401/403 from the API does not always mean the session ended - a plain
// permission error is also a 403. Only send the user to the login page when
// the server confirms they really are signed out; otherwise let the caller
// show the real error message.
import router from "../router";

export async function redirectIfLoggedOut() {
	if (router.currentRoute.value.name === "Login") return;
	try {
		const res = await fetch("/api/method/frappe.auth.get_logged_user", { headers: { Accept: "application/json" } });
		if (res.ok) {
			const data = await res.json();
			if (data.message && data.message !== "Guest") return;
		}
	} catch {
		// Network trouble is not a logout either.
		return;
	}
	router.push("/e-recruitment/login");
}
