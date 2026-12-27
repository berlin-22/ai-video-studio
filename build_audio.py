import json
import math
import os
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

EDGE_TTS = r"d:\whose_fault\freepi_reel\.tts_venv\Scripts\edge-tts.exe"
VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+8%"

BASE = Path(r"d:\whose_fault\freepi_reel")
AUDIO_DIR = BASE / "audio"
ASSETS_DIR = BASE / "assets"
EDIT_DIR = BASE / "edit"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
EDIT_DIR.mkdir(parents=True, exist_ok=True)

SR = 48000

SCENES = [
    {
        "id": "hook",
        "text": "Stop paying for AI coding tools. Meet Freepi, a free AI coding agent in your terminal.",
        "lead_in": 0.12,
        "tail_pad": 0.25,
    },
    {
        "id": "terminal",
        "text": "Run one command. No credit card, no API key. Free models every day right inside your terminal.",
        "lead_in": 0.12,
        "tail_pad": 0.28,
    },
    {
        "id": "showcase",
        "text": "It reads files, edits code, runs tests, searches the web, and even builds images from one prompt.",
        "lead_in": 0.12,
        "tail_pad": 0.28,
    },
    {
        "id": "proof",
        "text": "Over sixty-nine thousand downloads and six point five trillion tokens processed, funded by tasteful terminal ads.",
        "lead_in": 0.12,
        "tail_pad": 0.28,
    },
    {
        "id": "tip",
        "text": "Great for side projects, learning, and fast prototyping. Zero setup, instant coding.",
        "lead_in": 0.12,
        "tail_pad": 0.25,
    },
    {
        "id": "cta",
        "text": "Want my referral link to try Freepi free? Follow this page and comment LINK below, and I will send it right over.",
        "lead_in": 0.12,
        "tail_pad": 1.10,  # >= 1s final hold
    },
]


def run(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr}")
    return res.stdout


def ffprobe_duration(path: Path) -> float:
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ])
    return float(out.strip())


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    assert sr == SR, f"Expected {SR}, got {sr}"
    return data


def write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray):
    n = min(len(left), len(right))
    stereo = np.stack([np.clip(left[:n], -0.99, 0.99), np.clip(right[:n], -0.99, 0.99)], axis=1)
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def detect_speech_bounds(samples: np.ndarray, thresh: float = 0.015):
    env = np.abs(samples)
    win = int(SR * 0.015)
    if len(env) < win:
        return 0.0, len(samples) / SR
    kernel = np.ones(win) / win
    sm = np.convolve(env, kernel, mode="same")
    idx = np.where(sm > thresh)[0]
    if len(idx) == 0:
        return 0.0, len(samples) / SR
    s0 = max(0.0, idx[0] / SR - 0.04)
    s1 = min(len(samples) / SR, idx[-1] / SR + 0.06)
    return s0, s1


def make_word_timings(text: str, start_s: float, end_s: float):
    words = text.split()
    weights = []
    for w in words:
        clean = re.sub(r"[^A-Za-z0-9]", "", w)
        wt = max(1.5, len(clean) ** 0.85)
        if w.endswith((".", "?", "!")):
            wt += 1.9
        elif w.endswith(","):
            wt += 1.0
        weights.append(wt)
    total_w = sum(weights)
    dur = max(0.2, end_s - start_s)
    cur = start_s
    items = []
    for w, wt in zip(words, weights):
        wd = dur * (wt / total_w)
        # Keep display text clean without trailing pause weighting
        items.append({
            "word": w,
            "start": round(cur, 3),
            "end": round(cur + wd, 3),
        })
        cur += wd
    return items


def chunk_captions(word_items):
    # Bold social Reel style: 2-3 words per caption cue, break on punctuation
    chunks = []
    buf = []
    for item in word_items:
        buf.append(item)
        ends_punct = item["word"].endswith((".", "?", "!", ","))
        dur = buf[-1]["end"] - buf[0]["start"]
        if len(buf) >= 3 or (len(buf) >= 2 and (ends_punct or dur >= 0.72)) or (ends_punct and dur >= 0.4):
            chunks.append({
                "text": " ".join(x["word"] for x in buf),
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
            })
            buf = []
    if buf:
        if chunks and (buf[-1]["end"] - buf[0]["start"] < 0.35):
            chunks[-1]["text"] += " " + " ".join(x["word"] for x in buf)
            chunks[-1]["end"] = buf[-1]["end"]
        else:
            chunks.append({
                "text": " ".join(x["word"] for x in buf),
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
            })
    return chunks


def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def synth_bgm(total_s: float) -> tuple[np.ndarray, np.ndarray]:
    n = int(total_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Warm minimal tech bed: Cm9 -> Abmaj7 -> Eb -> Bb (2.8s each)
    chords = [
        [130.81, 155.56, 196.00, 233.08, 293.66],  # Cm9
        [103.83, 155.56, 196.00, 246.94, 311.13],  # Abmaj7
        [155.56, 196.00, 233.08, 311.13, 392.00],  # Eb
        [116.54, 174.61, 233.08, 293.66, 349.23],  # Bb
    ]
    chord_len = 3.2
    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)

    num_chords = int(math.ceil(total_s / chord_len))
    for i in range(num_chords):
        c_start = i * chord_len
        c_end = min(total_s, (i + 1) * chord_len)
        s0, s1 = int(c_start * SR), int(c_end * SR)
        if s1 <= s0:
            continue
        lt = np.arange(s1 - s0, dtype=np.float32) / SR
        dur = c_end - c_start
        env = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (dur - lt) / 0.45)
        freqs = chords[i % len(chords)]
        for k, f in enumerate(freqs):
            det = 0.0025 if k % 2 == 0 else -0.0025
            sig_l = np.sin(2 * np.pi * f * (1 + det) * lt) + 0.18 * np.sin(2 * np.pi * f * 2 * lt)
            sig_r = np.sin(2 * np.pi * f * (1 - det) * lt) + 0.18 * np.sin(2 * np.pi * f * 2 * lt)
            pan = 0.35 + 0.3 * (k / max(1, len(freqs) - 1))
            pad_l[s0:s1] += sig_l * env * (0.045 * (1.0 - pan + 0.3))
            pad_r[s0:s1] += sig_r * env * (0.045 * (pan + 0.3))

    # Subtle pulsing sub-kick every 0.5s (120 BPM) for social Reel momentum
    beat_s = 0.5
    for b in np.arange(0.0, total_s - 0.1, beat_s):
        s0 = int(b * SR)
        blen = int(0.16 * SR)
        s1 = min(n, s0 + blen)
        lt = np.arange(s1 - s0, dtype=np.float32) / SR
        freq_sweep = 92.0 * np.exp(-lt * 22.0) + 42.0
        phase = 2 * np.pi * np.cumsum(freq_sweep) / SR
        kick = np.sin(phase) * np.exp(-lt * 16.0) * 0.075
        pad_l[s0:s1] += kick
        pad_r[s0:s1] += kick

    # Subtle airy hi-hat tick on off-beats
    rng = np.random.default_rng(42)
    for b in np.arange(0.25, total_s - 0.08, beat_s):
        s0 = int(b * SR)
        hlen = int(0.045 * SR)
        s1 = min(n, s0 + hlen)
        lt = np.arange(s1 - s0, dtype=np.float32) / SR
        noise = rng.normal(0, 1, s1 - s0).astype(np.float32)
        # simple high-pass via diff
        hp = np.diff(noise, prepend=0.0) * np.exp(-lt * 95.0) * 0.012
        pad_l[s0:s1] += hp * 0.85
        pad_r[s0:s1] += hp * 1.15

    # Gentle master fade in/out
    fade_in = np.minimum(1.0, t / 0.35)
    fade_out = np.minimum(1.0, (total_s - t) / 0.9)
    env_m = np.clip(fade_in * fade_out, 0.0, 1.0)
    return pad_l * env_m, pad_r * env_m


def add_sfx_thud(buf_l, buf_r, time_s: float, gain: float = 0.22):
    s0 = int(max(0.0, time_s) * SR)
    length = int(0.22 * SR)
    s1 = min(len(buf_l), s0 + length)
    if s1 <= s0:
        return
    lt = np.arange(s1 - s0, dtype=np.float32) / SR
    f = 135.0 * np.exp(-lt * 18.0) + 46.0
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-lt * 15.0) * gain
    buf_l[s0:s1] += sig
    buf_r[s0:s1] += sig


def add_sfx_pop(buf_l, buf_r, time_s: float, freq: float = 520.0, gain: float = 0.14):
    s0 = int(max(0.0, time_s) * SR)
    length = int(0.09 * SR)
    s1 = min(len(buf_l), s0 + length)
    if s1 <= s0:
        return
    lt = np.arange(s1 - s0, dtype=np.float32) / SR
    f = freq * (1.0 + 0.5 * np.exp(-lt * 55.0))
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-lt * 42.0) * gain
    buf_l[s0:s1] += sig
    buf_r[s0:s1] += sig


def add_sfx_chime(buf_l, buf_r, time_s: float, gain: float = 0.16):
    for offset, freq in [(0.0, 587.33), (0.075, 880.0), (0.15, 1174.66)]:
        s0 = int(max(0.0, time_s + offset) * SR)
        length = int(0.45 * SR)
        s1 = min(len(buf_l), s0 + length)
        if s1 <= s0:
            continue
        lt = np.arange(s1 - s0, dtype=np.float32) / SR
        sig = (np.sin(2 * np.pi * freq * lt) + 0.25 * np.sin(2 * np.pi * freq * 2 * lt))
        sig *= np.minimum(1.0, lt / 0.008) * np.exp(-lt * 7.5) * gain
        buf_l[s0:s1] += sig * 0.9
        buf_r[s0:s1] += sig * 1.0


def main():
    scene_manifest = []
    all_words = []
    vo_segments = []
    cursor = 0.0

    for sc in SCENES:
        raw_mp3 = AUDIO_DIR / f"{sc['id']}_andrew.mp3"
        proc_wav = AUDIO_DIR / f"{sc['id']}.wav"

        # Generate natural neural voiceover with Edge TTS (retry transient 1006 closes)
        if not raw_mp3.exists() or raw_mp3.stat().st_size < 1000:
            import time
            last_err = None
            for attempt in range(1, 5):
                try:
                    run([
                        EDGE_TTS,
                        "--voice", VOICE,
                        "--rate", RATE,
                        "--text", sc["text"],
                        "--write-media", str(raw_mp3),
                    ])
                    if raw_mp3.exists() and raw_mp3.stat().st_size >= 1000:
                        break
                except Exception as e:
                    last_err = e
                    print(f"  retry {attempt}/4 for {sc['id']}: {str(e)[:120]}")
                    time.sleep(2.0 * attempt)
            else:
                raise RuntimeError(f"Failed TTS for {sc['id']}: {last_err}")
            time.sleep(0.8)

        # Clean EQ + gentle compression (keep Andrew's natural cadence intact!)
        run([
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-af", "highpass=f=85,lowpass=f=13000,acompressor=threshold=-20dB:ratio=2.8:attack=5:release=60",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            str(proc_wav),
        ])

        samples = read_wav_mono(proc_wav)
        s0, s1 = detect_speech_bounds(samples)
        trimmed = samples[int(s0 * SR):int(s1 * SR)].copy()

        # Hard Rule 3 (video-use): 30ms fade in/out at every segment boundary
        fade_n = min(int(0.03 * SR), len(trimmed) // 4)
        if fade_n > 0:
            trimmed[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
            trimmed[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

        vo_dur = len(trimmed) / SR
        scene_start = cursor
        vo_start = scene_start + sc["lead_in"]
        vo_end = vo_start + vo_dur
        scene_dur = round(sc["lead_in"] + vo_dur + sc["tail_pad"], 3)
        scene_end = round(scene_start + scene_dur, 3)

        words = make_word_timings(sc["text"], vo_start, vo_end)
        all_words.extend(words)
        vo_segments.append((vo_start, trimmed))

        scene_manifest.append({
            "id": sc["id"],
            "text": sc["text"],
            "start": round(scene_start, 3),
            "duration": scene_dur,
            "end": scene_end,
            "vo_start": round(vo_start, 3),
            "vo_end": round(vo_end, 3),
            "vo_dur": round(vo_dur, 3),
        })
        print(f"Scene {sc['id']:9s}: {scene_start:5.2f}s -> {scene_end:5.2f}s (dur {scene_dur:.2f}s, vo {vo_dur:.2f}s)")
        cursor = scene_end

    total_s = round(cursor, 3)
    print(f"TOTAL DURATION: {total_s:.3f}s")

    # Save captions (both Remotion schema and SRT)
    chunks = chunk_captions(all_words)
    remotion_captions = [
        {
            "text": (" " if i > 0 else "") + w["word"],
            "startMs": int(round(w["start"] * 1000)),
            "endMs": int(round(w["end"] * 1000)),
            "timestampMs": int(round(w["start"] * 1000)),
            "confidence": 1.0,
        }
        for i, w in enumerate(all_words)
    ]
    (EDIT_DIR / "captions_remotion.json").write_text(json.dumps(remotion_captions, indent=2), encoding="utf-8")
    (EDIT_DIR / "caption_chunks.json").write_text(json.dumps(chunks, indent=2), encoding="utf-8")

    srt_lines = []
    for i, c in enumerate(chunks, 1):
        srt_lines.append(f"{i}\n{fmt_srt_time(c['start'])} --> {fmt_srt_time(c['end'])}\n{c['text'].upper()}\n")
    (EDIT_DIR / "master.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    # Build audio buffers
    n_total = int(math.ceil(total_s * SR))
    vo_track = np.zeros(n_total, dtype=np.float32)
    for vs, arr in vo_segments:
        s0 = int(vs * SR)
        s1 = min(n_total, s0 + len(arr))
        vo_track[s0:s1] += arr[:s1 - s0]

    # Normalize VO gently before ducking BGM
    peak_vo = np.max(np.abs(vo_track)) + 1e-6
    vo_track = vo_track / peak_vo * 0.85

    bgm_l, bgm_r = synth_bgm(total_s)
    # Pad/trim bgm to n_total
    bgm_l = np.pad(bgm_l, (0, max(0, n_total - len(bgm_l))))[:n_total]
    bgm_r = np.pad(bgm_r, (0, max(0, n_total - len(bgm_r))))[:n_total]

    # Compute smooth speech ducking envelope (~-12 dB under voice)
    env_vo = np.abs(vo_track)
    k = int(SR * 0.18)
    sm_vo = np.convolve(env_vo, np.ones(k, dtype=np.float32) / k, mode="same")
    duck = np.where(sm_vo > 0.03, 0.30, 0.85).astype(np.float32)
    # Smooth ducking curve
    k2 = int(SR * 0.25)
    duck = np.convolve(duck, np.ones(k2, dtype=np.float32) / k2, mode="same")

    # Restrained SFX tied strictly to visible beats (8 total!)
    sfx_l = np.zeros(n_total, dtype=np.float32)
    sfx_r = np.zeros(n_total, dtype=np.float32)
    add_sfx_thud(sfx_l, sfx_r, 0.0, 0.22)  # hook frame 0 land
    for sc in scene_manifest[1:]:
        add_sfx_thud(sfx_l, sfx_r, sc["start"], 0.16)  # scene cut land
    # Extra crisp UI chime on CTA follow/comment payoff
    cta = scene_manifest[-1]
    add_sfx_pop(sfx_l, sfx_r, cta["start"] + 1.25, 620.0, 0.13)
    add_sfx_chime(sfx_l, sfx_r, cta["start"] + 2.35, 0.13)

    mix_l = vo_track + bgm_l * duck + sfx_l
    mix_r = vo_track + bgm_r * duck + sfx_r

    raw_mix = AUDIO_DIR / "mix_raw.wav"
    final_mix = ASSETS_DIR / "final_mix.wav"
    write_wav_stereo(raw_mix, mix_l, mix_r)

    # Separate VO and BGM stems also saved for HyperFrames Studio editability
    write_wav_stereo(ASSETS_DIR / "vo_track.wav", vo_track, vo_track)
    write_wav_stereo(ASSETS_DIR / "bgm_track.wav", bgm_l * duck + sfx_l, bgm_r * duck + sfx_r)

    # Two-pass loudnorm to -14 LUFS, true peak <= -1.5 dBTP (video-use rule)
    p1 = subprocess.run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if m:
        stats = json.loads(m.group(0))
        af2 = (
            f"loudnorm=I=-14:TP=-1.5:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
    else:
        af2 = "loudnorm=I=-14:TP=-1.5:LRA=11"

    run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", af2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(final_mix)
    ])

    # Measure final loudness
    eb = subprocess.run([
        "ffmpeg", "-i", str(final_mix), "-af", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    summary = [line.strip() for line in eb.stderr.splitlines() if "I:" in line or "Peak:" in line or "LRA:" in line][-6:]
    print("=== LOUDNORM EBUR128 ===")
    for line in summary:
        print(" ", line)

    manifest = {
        "total_duration_s": total_s,
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "scenes": scene_manifest,
        "caption_chunks": chunks,
        "referral_url": "https://freepi.ai/?ref=egxys6vn",
    }
    (EDIT_DIR / "timeline_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("WROTE:", EDIT_DIR / "timeline_manifest.json")
    print("WROTE:", EDIT_DIR / "master.srt")
    print("WROTE:", EDIT_DIR / "captions_remotion.json")
    print("WROTE:", final_mix)


if __name__ == "__main__":
    main()
