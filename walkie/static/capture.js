const RATE = 16000;
const MAX_SAMPLES = RATE * 30;

function encodeWav(blocks, count) {
  const buffer = new ArrayBuffer(44 + count * 2);
  const header = new DataView(buffer);
  for (const [offset, value] of [[0, "RIFF"], [8, "WAVE"], [12, "fmt "], [36, "data"]]) {
    for (let i = 0; i < 4; i += 1) header.setUint8(offset + i, value.charCodeAt(i));
  }
  header.setUint32(4, 36 + 2 * count, true);
  header.setUint32(16, 16, true);
  header.setUint16(20, 1, true);
  header.setUint16(22, 1, true);
  header.setUint32(24, RATE, true);
  header.setUint32(28, RATE * 2, true);
  header.setUint16(32, 2, true);
  header.setUint16(34, 16, true);
  header.setUint32(40, 2 * count, true);
  let n = 0;
  for (const block of blocks) {
    for (const sample of block) {
      const normalized = Math.max(-1, Math.min(1, sample));
      header.setInt16(44 + 2 * n, Math.round(normalized * (normalized < 0 ? 32768 : 32767)), true);
      n += 1;
    }
  }
  return buffer;
}

export class Capture {
  current;

  async start(signal) {
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext || !window.AudioWorkletNode) {
      throw new Error("Use a browser with local microphone access and AudioWorklet.");
    }
    const clip = { blocks: [], samples: 0, stream: null, context: null };
    this.current = clip;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
      });
      clip.stream = stream;
      if (signal.aborted) throw new DOMException("Recording cancelled", "AbortError");
      const context = new AudioContext({ sampleRate: RATE });
      clip.context = context;
      if (context.sampleRate !== RATE) throw new Error("This browser could not open 16 kHz audio.");
      await context.audioWorklet.addModule("/worklet.js");
      if (signal.aborted) throw new DOMException("Recording cancelled", "AbortError");
      const source = context.createMediaStreamSource(stream);
      const input = new AudioWorkletNode(context, "walkie-capture", { channelCount: 1 });
      const mute = context.createGain();
      mute.gain.value = 0;
      source.connect(input).connect(mute).connect(context.destination);
      input.port.onmessage = ({ data }) => {
        if (this.current !== clip || clip.samples >= MAX_SAMPLES) return;
        const block = data.subarray(0, MAX_SAMPLES - clip.samples);
        clip.blocks.push(block);
        clip.samples += block.length;
      };
      await context.resume();
    } catch (error) {
      this.release(clip);
      if (this.current === clip) this.current = null;
      throw error;
    }
  }

  release(clip) {
    if (!clip) return;
    clip.stream?.getTracks().forEach((track) => track.stop());
    if (clip.context && clip.context.state !== "closed") clip.context.close().catch(() => {});
  }

  end() {
    const clip = this.current;
    this.current = null;
    this.release(clip);
    return encodeWav(clip.blocks, clip.samples);
  }

  cancel() {
    const clip = this.current;
    this.current = null;
    this.release(clip);
  }
}
