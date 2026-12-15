"""Synthesize the active song as a stereo WAV, frame-synced to the video and seamlessly looping.

Run: SONG=fur_elise uv run --python 3.12 --with numpy make_audio.py
"""
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import notes as N  # noqa: E402

SR = 48000
LENGTH = N.TOTAL_FRAMES / N.FPS


def midi_to_hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def piano_note(freq, hold, velocity):
    """Additive piano-ish tone: inharmonic partials, two-stage decay, damper release."""
    n = int((hold + 1.8) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    brightness = 0.55 + 0.35 * velocity
    for k in range(1, 12):
        fk = k * freq * np.sqrt(1 + 0.00035 * k * k)
        if fk > SR * 0.45:
            break
        amp = brightness ** (k - 1) / k ** 1.2
        decay = (0.9 + freq / 700) * (1 + 0.45 * (k - 1))
        env = 0.65 * np.exp(-t * decay * 2.2) + 0.35 * np.exp(-t * decay * 0.45)
        phase = 0.7 * k
        # two slightly detuned strings give the gentle piano beating
        tone = np.sin(2 * np.pi * fk * t + phase) + np.sin(2 * np.pi * fk * 1.0007 * t + phase)
        out += 0.5 * amp * env * tone
    attack = np.minimum(t / 0.004, 1.0)
    release = np.where(t > hold, np.exp(-(t - hold) / 0.2), 1.0)
    return out * attack * release * velocity


def drum(velocity):
    """Low cinematic drum: a sine whose pitch drops fast, plus a short soft noise hit."""
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    freq = 46 + 70 * np.exp(-t * 22)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 4.5)
    noise = np.random.default_rng(7).standard_normal(n) * np.exp(-t * 35)
    for i in range(1, n):   # darken the noise so it reads as a skin, not a hiss
        noise[i] = 0.15 * noise[i] + 0.85 * noise[i - 1]
    return (body + 0.6 * noise) * np.minimum(t / 0.002, 1.0) * velocity


def flute_note(freq, hold, velocity):
    """Breathy whistle/flute: few harmonics, soft attack, delayed vibrato, a little air."""
    n = int((hold + 0.5) * SR)
    t = np.arange(n) / SR
    vibrato = 1 + 0.0045 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.18) / 0.25, 0, 1)
    phase = 2 * np.pi * freq * np.cumsum(vibrato) / SR
    tone = np.sin(phase) + 0.32 * np.sin(2 * phase) + 0.12 * np.sin(3 * phase) + 0.05 * np.sin(4 * phase)
    air = np.convolve(np.random.default_rng(int(freq)).standard_normal(n), np.ones(9) / 9, mode="same")
    attack = np.clip(t / 0.035, 0, 1)
    release = np.where(t > hold, np.exp(-(t - hold) / 0.09), 1.0)
    return (0.5 * tone + 0.12 * air) * attack * np.exp(-t * 0.3) * release * velocity


def strings_note(freq, hold, velocity):
    """Bowed string: band-limited sawtooth, two slightly detuned players, delayed vibrato."""
    n = int((hold + 0.35) * SR)
    t = np.arange(n) / SR
    vibrato = 1 + 0.003 * np.sin(2 * np.pi * 5.8 * t) * np.clip((t - 0.12) / 0.2, 0, 1)
    out = np.zeros(n)
    for detune in (0.9977, 1.0023):
        phase = 2 * np.pi * freq * detune * np.cumsum(vibrato) / SR
        for k in range(1, 24):
            if k * freq > SR * 0.42:
                break
            out += np.sin(k * phase) / k * 0.93 ** k   # gentle rolloff: rosin, not buzz
    attack = np.clip(t / 0.018, 0, 1)
    release = np.where(t > hold, np.exp(-(t - hold) / 0.07), 1.0)
    return 0.3 * out * attack * np.exp(-t * 0.35) * release * velocity


def guitar_note(freq, hold, velocity):
    """Plucked steel string, Karplus-Strong: a noise burst circulating in a damped delay line."""
    n = int((hold + 2.0) * SR)
    period = max(2, int(round(SR / freq)))
    rng = np.random.default_rng(int(freq * 100))
    out = np.zeros(n + period)
    burst = rng.uniform(-1, 1, period)
    out[:period] = np.convolve(burst, [0.35, 0.65], mode="same")   # pick near the bridge: bright
    t60 = max(1.2, 4.5 - freq / 250)                                # low strings ring longer
    loss = 10 ** (-3 / (t60 * freq))
    for i in range(period, n, period):
        prev = out[i - period:i]
        older = out[i - period - 1:i - 1] if i - period - 1 >= 0 else np.concatenate(([0.0], prev[:-1]))
        out[i:i + period] = loss * 0.5 * (prev + older)
    out = out[:n]
    t = np.arange(n) / SR
    damp = np.where(t > hold, np.exp(-(t - hold) / 0.25), 1.0)     # finger mutes the string
    return 0.6 * out * damp * velocity


def hat(velocity):
    """Closed hi-hat: a very short high-passed noise tick."""
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(11).standard_normal(n)
    bright = np.diff(noise, prepend=0.0)
    return bright * np.exp(-t * 70) * velocity


def events(loops):
    for loop in loops:
        for step, release, extra, midi, velocity, voice in N.audio_events(loop * N.LOOP_STEPS):
            start = N.exact_seconds(step)
            yield start, N.exact_seconds(release) - start + extra, midi, velocity, voice


def reverb(dry, seed):
    """Convolve with a short exponentially decaying noise tail (small room)."""
    rng = np.random.default_rng(seed)
    n_ir = int(1.6 * SR)
    t = np.arange(n_ir) / SR
    ir = rng.standard_normal(n_ir) * np.exp(-t / 0.35)
    # one-pole lowpass so the tail is warm rather than hissy
    alpha = 0.25
    for i in range(1, n_ir):
        ir[i] = alpha * ir[i] + (1 - alpha) * ir[i - 1]
    ir /= np.sqrt(np.sum(ir ** 2))
    size = 1 << int(np.ceil(np.log2(len(dry) + n_ir)))
    wet = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(ir, size), size)[: len(dry)]
    return wet


def main():
    # Render the repetitions before and after too, then keep the middle one: its start
    # already carries the ringing tails of the previous pass, so the WAV loops seamlessly.
    loop_len = int(round(LENGTH * SR))
    passes = int(np.ceil(4.0 / LENGTH))     # enough passes for note tails and reverb (< 4 s)
    offset = passes * loop_len + SR
    total = (2 * passes + 1) * loop_len + 2 * SR
    left = np.zeros(total)
    right = np.zeros(total)
    drum_hit = None
    for start, hold, midi, velocity, voice in events(range(-passes, passes + 1)):
        if voice == "drum":
            drum_hit = drum_hit if drum_hit is not None else drum(1.0)
            tone, pan = drum_hit * velocity, 0.0
        elif voice == "hat":
            tone, pan = hat(velocity), 0.35
        elif voice == "flute":
            tone, pan = flute_note(midi_to_hz(midi), hold, velocity), 0.1
        elif voice == "guitar":
            tone = guitar_note(midi_to_hz(midi), hold, velocity)
            pan = np.clip((midi - 60) / 30, -0.4, 0.4)
        elif voice == "strings":
            tone = strings_note(midi_to_hz(midi), hold, velocity)
            pan = np.clip((midi - 62) / 30, -0.5, 0.5)
        else:
            tone = piano_note(midi_to_hz(midi), hold, velocity)
            pan = np.clip((midi - 62) / 28, -0.6, 0.6)
        i0 = offset + int(round(start * SR))
        tone = tone[: total - i0]
        theta = (pan + 1) * np.pi / 4
        left[i0 : i0 + len(tone)] += np.cos(theta) * tone
        right[i0 : i0 + len(tone)] += np.sin(theta) * tone

    left += 0.22 * reverb(left, 1)
    right += 0.22 * reverb(right, 2)

    stereo = np.stack([left, right], axis=1)[offset : offset + loop_len]
    stereo *= 0.9 / np.max(np.abs(stereo))
    # plucked sounds put most energy in the attack; a soft limiter lifts the body so every
    # video sits near the same loudness (~ -16 dBFS RMS)
    target = 10 ** (-16 / 20)
    rms = np.sqrt(np.mean(stereo ** 2))
    if rms < target * 0.8:
        drive = target / rms
        stereo = np.tanh(stereo * drive) / np.tanh(0.9 * drive) * 0.9
        print(f"limiter: rms {20 * np.log10(rms):.1f} -> {20 * np.log10(np.sqrt(np.mean(stereo ** 2))):.1f} dBFS")

    pcm = (stereo * 32767).astype("<i2")
    out_path = HERE / f"{N.SLUG}.wav"
    with wave.open(str(out_path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(pcm.tobytes())
    print(f"wrote {out_path} ({LENGTH:.1f}s)")


if __name__ == "__main__":
    main()
