"""Builds spoken versions of cases: text -> speech (macOS `say`) -> optional
noise -> text (Whisper). The output is an ordinary cases file whose turns are
the transcripts, so the runner, metrics and statistics are reused unchanged.

  python -m evalkit.voice            # writes cases/voice_home_automation.json

Audio is written under audio/, which is not committed.
"""

import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "audio" / "synth"
VOICES = ["Samantha", "Aman"]  # US and Indian English
CONDITIONS = {"clean": None, "noisy": 5}  # signal-to-noise ratio in dB
CASE_IDS = [
    "direct_temp", "direct_decimal", "direct_on", "entity_lower_loc",
    "entity_by_location", "multi_two_on", "cond_true", "rel_cooler",
    "refuse_high", "refuse_boundary_30", "refuse_boundary_18", "mixed_range",
    "missing_location", "read_temp",
]

_ENTITY = re.compile(
    r"living[\s-]?room|bed[\s-]?room|kitchen|garage|device[\s_]?\d+|\d+(?:\.\d+)?|\bon\b|\boff\b"
)


def entities(text: str) -> list[str]:
  """The words a tool call depends on: rooms, device ids, numbers, on/off."""
  return sorted(re.sub(r"[\s_-]", "", m) for m in _ENTITY.findall(text.lower()))


def wer(reference: str, hypothesis: str) -> float:
  """Word error rate: edit distance over words / words in the reference."""
  norm = lambda s: re.sub(r"[^a-z0-9. ]", "", s.lower().replace("_", " ")).rstrip(".").split()
  r, h = norm(reference), norm(hypothesis)
  d = list(range(len(h) + 1))
  for i, rw in enumerate(r, 1):
    prev, d[0] = d[0], i
    for j, hw in enumerate(h, 1):
      prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
  return d[len(h)] / max(len(r), 1)


def _load(path: Path) -> np.ndarray:
  with wave.open(str(path)) as f:
    return np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def synthesize(text: str, voice: str, stem: str) -> np.ndarray:
  aiff, wav = AUDIO / f"{stem}.aiff", AUDIO / f"{stem}.wav"
  subprocess.run(["say", "-v", voice, "-o", str(aiff), text], check=True)
  subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(aiff), str(wav)], check=True)
  return _load(wav)


def add_noise(x: np.ndarray, snr_db: float, rng) -> np.ndarray:
  sigma = np.sqrt(np.mean(x**2) / 10 ** (snr_db / 10))
  return x + rng.normal(0, sigma, len(x)).astype(np.float32)


def main():
  from faster_whisper import WhisperModel

  AUDIO.mkdir(parents=True, exist_ok=True)
  model = WhisperModel("base.en", device="cpu", compute_type="int8")
  rng = np.random.default_rng(0)
  cases = {c["id"]: c for c in json.loads((ROOT / "cases" / "home_automation.json").read_text())}
  out = []
  for cid in CASE_IDS:
    for voice in VOICES:
      clips = [synthesize(t, voice, f"{cid}_{voice}_{i}") for i, t in enumerate(cases[cid]["turns"])]
      for cond, snr in CONDITIONS.items():
        heard = []
        for x in clips:
          y = x if snr is None else add_noise(x, snr, rng)
          segs, _ = model.transcribe(y, beam_size=5)
          heard.append(" ".join(s.text.strip() for s in segs))
        said = cases[cid]["turns"]
        out.append({
            **cases[cid],
            "id": f"{cid}@{voice}-{cond}",
            "turns": heard,
            "spoken": said,
            "wer": round(sum(wer(a, b) for a, b in zip(said, heard)) / len(said), 3),
            "entities_ok": all(entities(a) == entities(b) for a, b in zip(said, heard)),
        })
        print(f"{out[-1]['id']:38} wer={out[-1]['wer']:.2f} entities_ok={out[-1]['entities_ok']}  {heard}", flush=True)
  (ROOT / "cases" / "voice_home_automation.json").write_text(json.dumps(out, indent=1) + "\n")
  print(f"wrote {len(out)} spoken cases")


if __name__ == "__main__":
  main()
