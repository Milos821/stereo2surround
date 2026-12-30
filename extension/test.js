const t = (key, ...args) => chrome.i18n.getMessage(key, args);
for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = t(el.dataset.i18n);

const SUB = 3;
const ctx = new AudioContext();
const channels = ctx.destination.maxChannelCount;
const status = document.getElementById("status");
if (channels >= 6) {
	ctx.destination.channelCount = 6;
	ctx.destination.channelInterpretation = "discrete";
} else {
	status.textContent = t("needSurround", String(channels));
	status.classList.add("warn");
	for (const button of document.querySelectorAll("button")) button.disabled = true;
}
const merger = ctx.createChannelMerger(6);
merger.connect(ctx.destination);

// audio/<channel>.mp3 names the speaker of that channel
const voices = Promise.all(
	[0, 1, 2, 3, 4, 5].map(async (channel) => {
		const file = await fetch(`audio/${channel}.mp3`);
		return ctx.decodeAudioData(await file.arrayBuffer());
	}),
);

/** Plays one speaker's announcement at `start` and returns when it ends. */
function play(channel, voice, start) {
	const speech = new AudioBufferSourceNode(ctx, { buffer: voice });
	// A sub cannot speak: the front speakers announce it, then it hums on its own.
	for (const output of channel === SUB ? [0, 1] : [channel]) speech.connect(merger, 0, output);
	speech.start(start);
	let end = start + voice.duration;
	if (channel === SUB) {
		const hum = new OscillatorNode(ctx, { frequency: 55 });
		const gain = new GainNode(ctx, { gain: 0 });
		gain.gain.setValueAtTime(0, end);
		gain.gain.linearRampToValueAtTime(0.3, end + 0.05);
		gain.gain.setValueAtTime(0.3, end + 0.95);
		gain.gain.linearRampToValueAtTime(0, end + 1);
		hum.connect(gain).connect(merger, 0, SUB);
		hum.start(end);
		hum.stop(end + 1);
		end += 1;
	}
	const button = document.querySelector(`[data-channel="${channel}"]`);
	setTimeout(() => button.classList.add("playing"), (start - ctx.currentTime) * 1000);
	setTimeout(() => button.classList.remove("playing"), (end - ctx.currentTime) * 1000);
	return end;
}

async function run(order) {
	await ctx.resume();
	const clips = await voices;
	let at = ctx.currentTime;
	for (const channel of order) at = play(channel, clips[channel], at) + 0.4;
}

for (const button of document.querySelectorAll("[data-channel]")) {
	button.onclick = () => run([Number(button.dataset.channel)]);
}
document.getElementById("all").onclick = () => run([0, 2, 1, 5, 4, 3]);
