const DEFAULTS = {
	enabled: true,
	off: [],
	center: 0.7,
	surround: 0.7,
	sub: 0.5,
};
const SLIDERS = ["center", "surround", "sub"];
const $ = (id) => document.getElementById(id);
const t = (key, ...args) => chrome.i18n.getMessage(key, args);

for (const el of document.querySelectorAll("[data-i18n]"))
	el.textContent = t(el.dataset.i18n);
for (const el of document.querySelectorAll("[data-i18n-label]"))
	el.setAttribute("aria-label", t(el.dataset.i18nLabel));

async function init() {
	const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
	const host = tab?.url?.startsWith("http") ? new URL(tab.url).hostname : "";
	let settings = await chrome.storage.sync.get(DEFAULTS);

	const probe = new AudioContext();
	const channels = probe.destination.maxChannelCount;
	await probe.close();
	$("status").textContent =
		channels >= 6
			? t("ready", String(channels))
			: t("needSurround", String(channels));
	$("status").classList.toggle("warn", channels < 6);

	const render = () => {
		$("enabled").checked = settings.enabled;
		for (const id of SLIDERS) {
			$(id).value = settings[id];
			$(id).previousElementSibling.textContent =
				`${Math.round(settings[id] * 100)} %`;
		}
		$("site").checked = !settings.off.includes(host);
	};
	const save = (patch) => {
		settings = { ...settings, ...patch };
		render();
		return chrome.storage.sync.set(patch);
	};

	$("site").parentElement.hidden = !host;
	$("siteLabel").textContent = t("onSite", host);
	$("enabled").onchange = (e) => save({ enabled: e.target.checked });
	for (const id of SLIDERS)
		$(id).oninput = (e) => save({ [id]: Number(e.target.value) });
	$("site").onchange = (e) =>
		save({
			off: e.target.checked
				? settings.off.filter((h) => h !== host)
				: [...settings.off, host],
		});
	$("reset").onclick = () =>
		save({
			center: DEFAULTS.center,
			surround: DEFAULTS.surround,
			sub: DEFAULTS.sub,
		});
	render();
}

init();
