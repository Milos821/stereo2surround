// Channel order: front left, front right, centre, sub, surround left, surround right
registerProcessor(
	"stereo2surround",
	class extends AudioWorkletProcessor {
		low = 0;
		hold = 0;
		// first-order low-pass at 120 Hz for the sub
		k = 1 - Math.exp((-2 * Math.PI * 120) / sampleRate);
		settings = { active: true, center: 0.7, surround: 0.7, sub: 0.5 };

		constructor() {
			super();
			this.port.onmessage = ({ data }) => Object.assign(this.settings, data);
		}

		process([input], [out]) {
			if (!input.length) return true;
			// Chrome may deliver stereo as six channels with four empty ones: real surround shows only in the samples.
			if (input.slice(2).some((channel) => channel.some((v) => v !== 0)))
				this.hold = 2 * sampleRate;
			if (this.hold > 0) {
				this.hold -= input[0].length;
				input.forEach((channel, i) => out[i]?.set(channel));
				return true;
			}
			const left = input[0];
			const right = input[1] ?? left;
			out[0].set(left);
			out[1]?.set(right);
			const { active, center, surround, sub } = this.settings;
			if (!active || out.length < 6) return true;
			for (let i = 0; i < left.length; i++) {
				const mid = (left[i] + right[i]) / 2;
				this.low += this.k * (mid - this.low);
				out[2][i] = mid * center;
				out[3][i] = this.low * sub;
				out[4][i] = left[i] * surround;
				out[5][i] = right[i] * surround;
			}
			return true;
		}
	},
);
