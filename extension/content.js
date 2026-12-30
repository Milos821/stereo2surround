const DEFAULTS = {
	enabled: true,
	off: [],
	center: 0.7,
	surround: 0.7,
	sub: 0.5,
};
const done = new WeakSet();
const nodes = new Set();
let settings = DEFAULTS;
let ready;

const active = () =>
	settings.enabled && !settings.off.includes(location.hostname);
const message = () => ({
	active: active(),
	center: settings.center,
	surround: settings.surround,
	sub: settings.sub,
});

const loaded = chrome.storage.sync.get(DEFAULTS).then((stored) => {
	settings = stored;
});
chrome.storage.onChanged.addListener((changes) => {
	for (const [key, { newValue }] of Object.entries(changes))
		settings = { ...settings, [key]: newValue };
	for (const node of nodes) node.port.postMessage(message());
});

async function setup() {
	const ctx = new AudioContext();
	if (ctx.destination.maxChannelCount < 6) {
		await ctx.close();
		return null;
	}
	ctx.destination.channelCount = 6;
	ctx.destination.channelInterpretation = "discrete";
	await ctx.audioWorklet.addModule(chrome.runtime.getURL("upmix.js"));
	return ctx;
}

// A same-origin URL can redirect to another origin, which currentSrc does not show. Only Chrome knows:
// capturing such an element throws.
function tainted(el) {
	try {
		for (const track of el.captureStream().getTracks()) track.stop();
		return false;
	} catch {
		return true;
	}
}

async function attach(el) {
	if (!(el instanceof HTMLMediaElement) || done.has(el) || !el.currentSrc)
		return;
	// A muted preview before any gesture has nothing to upmix, and Chrome would refuse to start the audio.
	if (el.muted && !navigator.userActivation.hasBeenActive) return;
	await loaded;
	// Web Audio outputs silence for cross-origin and DRM media: never touch those elements.
	if (
		!active() ||
		el.mediaKeys ||
		new URL(el.currentSrc).origin !== location.origin
	)
		return;
	ready ??= setup();
	const ctx = await ready;
	if (!ctx) return;
	await ctx.resume();
	if (done.has(el) || tainted(el)) return;
	done.add(el);
	const node = new AudioWorkletNode(ctx, "stereo2surround", {
		outputChannelCount: [6],
	});
	node.port.postMessage(message());
	ctx.createMediaElementSource(el).connect(node).connect(ctx.destination);
	nodes.add(node);
}

document.addEventListener("playing", (e) => attach(e.target), true);
// Chrome starts audio only after a user gesture, and counts a mouse gesture from mousedown on:
// pointerdown would be too early and logs a warning.
function catchUp() {
	for (const el of document.querySelectorAll("video,audio"))
		if (!el.paused) attach(el);
}
document.addEventListener("click", catchUp, true);
document.addEventListener("keydown", catchUp, true);
