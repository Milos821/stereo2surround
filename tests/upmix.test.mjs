import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const RATE = 48000;
const code = readFileSync(
	new URL("../extension/upmix.js", import.meta.url),
	"utf8",
);

function processor(settings = {}) {
	let Processor;
	vm.runInNewContext(code, {
		sampleRate: RATE,
		AudioWorkletProcessor: class {
			port = {};
		},
		registerProcessor: (_name, cls) => {
			Processor = cls;
		},
	});
	const p = new Processor();
	p.port.onmessage({ data: settings });
	return p;
}

const block = (value) => new Float32Array(128).fill(value);
function run(p, input, channels = 6) {
	const out = Array.from({ length: channels }, () => new Float32Array(128));
	assert.equal(p.process([input], [out]), true);
	return out.map((channel) => channel[127]);
}
const close = (actual, expected) =>
	actual.forEach((v, i) =>
		assert.ok(Math.abs(v - expected[i]) < 0.01, `ch${i}: ${v}`),
	);

test("stereo fills all six channels", () => {
	const p = processor({ center: 1, surround: 0.5, sub: 1 });
	let out;
	for (let i = 0; i < 100; i++) out = run(p, [block(0.4), block(0.2)]);
	close(out, [0.4, 0.2, 0.3, 0.3, 0.2, 0.1]);
});

test("six channels with four empty ones count as stereo", () => {
	const out = run(processor(), [
		block(0.4),
		block(0.4),
		block(0),
		block(0),
		block(0),
		block(0),
	]);
	assert.ok(out[2] > 0 && out[4] > 0);
});

test("real surround passes through unchanged", () => {
	const input = [block(0), block(0), block(0.5), block(0), block(0), block(0)];
	close(run(processor(), input), [0, 0, 0.5, 0, 0, 0]);
});

test("a quiet passage in real surround is not upmixed", () => {
	const p = processor();
	run(p, [block(0.1), block(0.1), block(0.5), block(0), block(0), block(0)]);
	close(
		run(p, [block(0.4), block(0.4), block(0), block(0), block(0), block(0)]),
		[0.4, 0.4, 0, 0, 0, 0],
	);
});

test("switched off leaves stereo as it was", () => {
	close(
		run(processor({ active: false }), [block(0.4), block(0.2)]),
		[0.4, 0.2, 0, 0, 0, 0],
	);
});

test("mono plays on both front speakers", () => {
	close(
		run(processor({ active: false }), [block(0.3)]),
		[0.3, 0.3, 0, 0, 0, 0],
	);
});
