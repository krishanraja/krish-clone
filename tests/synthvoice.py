"""Synthetic voices made with numpy: harmonic tones shaped into syllables and pauses. Nothing of Krish's."""

from __future__ import annotations

import numpy

RATE = 16_000
TIMBRES = {
    "krish": [1.0, 0.8, 0.6, 0.5, 0.3, 0.2, 0.15, 0.1],
    "stranger": [0.2, 0.3, 1.0, 0.2, 0.9, 0.1, 0.6, 0.4],
}


def voice(*, timbre="krish", f0=120.0, swing=3.0, rate=4.0, phrase=6, pause=0.5, seconds=12.0, seed=0, jitter=0.15):
    """`swing` semitones either side of f0, `rate` syllables a second, a `pause` after every `phrase` syllables."""
    rng = numpy.random.default_rng(seed)
    weights = numpy.array(TIMBRES[timbre] if isinstance(timbre, str) else timbre, dtype=float)
    weights = weights * (1 + jitter * rng.standard_normal(len(weights)))
    out, t0 = [], 0.0
    syllable = int(RATE / rate)
    total = int(RATE * seconds)
    count = 0
    while sum(len(o) for o in out) < total:
        t = (numpy.arange(syllable) / RATE) + t0
        semis = swing * numpy.sin(2 * numpy.pi * 0.35 * t + rng.uniform(0, 0.3))
        freq = f0 * 2 ** (semis / 12)
        phase = 2 * numpy.pi * numpy.cumsum(freq) / RATE
        tone = sum(w * numpy.sin((k + 1) * phase) for k, w in enumerate(weights))
        envelope = numpy.zeros(syllable)
        on = int(syllable * 0.75)
        envelope[:on] = numpy.hanning(on)
        out.append(0.3 * tone / weights.sum() * envelope)
        t0 += syllable / RATE
        count += 1
        if pause and count % phrase == 0:
            gap = int(RATE * pause)
            out.append(numpy.zeros(gap))
            t0 += gap / RATE
    x = numpy.concatenate(out)[:total]
    return (x + 1e-4 * rng.standard_normal(len(x))).astype(numpy.float32)


def embed(samples):
    """A stand-in for ECAPA: mean-removed log energy in 12 bands from 80 Hz to 1.1 kHz, unit length. Timbre moves it."""
    x = numpy.asarray(samples, dtype=numpy.float64)
    spectrum = numpy.abs(numpy.fft.rfft(x)) ** 2
    freqs = numpy.fft.rfftfreq(len(x), 1 / RATE)
    edges = numpy.geomspace(80, 1100, 13)
    bands = numpy.array([spectrum[(freqs >= a) & (freqs < b)].sum() for a, b in zip(edges[:-1], edges[1:])])
    v = numpy.log(bands + 1e-9)
    v = v - v.mean()
    return v / numpy.linalg.norm(v)


def write_wav(path, samples):
    import wave

    data = (numpy.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(data)
    return path


def read_wav(path):
    import wave

    with wave.open(str(path), "rb") as handle:
        raw = handle.readframes(handle.getnframes())
    return (numpy.frombuffer(raw, dtype="<i2").astype(numpy.float32) / 32767)
