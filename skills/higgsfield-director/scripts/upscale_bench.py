#!/usr/bin/env python3
"""upscale_bench — the benchmark of `hfd.py upscale` on synthetic clips, so every number can be measured again.

Standard library only; runs ffmpeg, ffprobe and hfd.py upscale, and writes only under --out (which must be a new or
empty folder, outside this repository). Nothing in it comes from a production: each clip is drawn by ffmpeg's own
sources (lavfi), made at the delivery size as the truth, shrunk and compressed like a generated take, then brought
back by each backend and measured against the truth.

  python3 upscale_bench.py --out /tmp/bench [--frames 48] [--backend-path DIR] [--skip-4k] [--backends lanczos,auto]

What a clip holds (the cases of section 10 of rniedson/hfd#58 that a synthetic source can stand for):
  - fast movement and colour: testsrc2, with its moving bar and running timecode (small text and digits);
  - low light and fine texture: a dark, low-contrast Mandelbrot;
  - sharp fine pattern: an elementary cellular automaton (rule 110), one-pixel cells;
  - intentional grain: temporal noise over the whole frame;
  - audio: a tone (one case without audio).
Not covered here, and so pending: real people, faces and hands, a real product, real typography and logos.

Output: results.json (machine, versions, one row per case and backend) and results.md (the same as a table).
"""
import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HFD = Path(__file__).resolve().parent / "hfd.py"
# (name, truth size, source size, target, audio)
CASES = [("landscape 480p→1080p", (1920, 1080), (854, 480), "1080p", True),
         ("landscape 720p→1080p", (1920, 1080), (1280, 720), "1080p", True),
         ("portrait 480p→1080p", (1080, 1920), (480, 854), "1080p", True),
         ("portrait 720p→1080p, no audio", (1080, 1920), (720, 1280), "1080p", False),
         ("landscape 1080p→2160p", (3840, 2160), (1920, 1080), "2160p", True)]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))}\n{p.stderr[-800:]}")
    return p


def truth(path, size, frames, audio):
    w, h = size
    half = h // 2
    graph = (f"[0]scale={w}:{half}[top];[1]eq=brightness=-0.22:contrast=0.8,scale={w // 2}:{h - half}[dark];"
             f"[2]scale={w - w // 2}:{h - half}:flags=neighbor[cells];[dark][cells]hstack[bottom];"
             "[top][bottom]vstack,noise=alls=5:allf=t,format=yuv444p")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={w}x{half}:rate=24",
           "-f", "lavfi", "-i", f"mandelbrot=s={w // 2}x{h - half}:rate=24",
           "-f", "lavfi", "-i", f"cellauto=rule=110:s={max(64, w // 8)}x{max(64, (h - half) // 8)}:rate=24"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000"]
    cmd += ["-filter_complex", graph, "-frames:v", str(frames), "-c:v", "ffv1"]
    if audio:
        cmd += ["-map", "3:a", "-c:a", "pcm_s16le", "-t", f"{frames / 24:.4f}"]
    run(cmd + [str(path)])


def source(truth_path, path, size, audio):
    run(["ffmpeg", "-v", "error", "-y", "-i", str(truth_path), "-vf", f"scale={size[0]}:{size[1]}:flags=area",
         "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p"] + (["-c:a", "aac"] if audio else ["-an"]) +
        [str(path)])


def metric(out, truth_path, kind):
    a = "[0]format=rgb24" + (",tblend=all_mode=difference" if kind == "temporal" else "") + "[a]"
    b = "[1]format=rgb24" + (",tblend=all_mode=difference" if kind == "temporal" else "") + "[b]"
    f = "ssim" if kind == "ssim" else "psnr"
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(out), "-i", str(truth_path), "-lavfi",
                        f"{a};{b};[a][b]{f}", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"All:([0-9.]+)" if f == "ssim" else r"average:([0-9.]+|inf)", p.stderr)
    return None if not m or m.group(1) == "inf" else round(float(m.group(1)), 4)


def machine():
    info = {"platform": platform.platform(), "machine": platform.machine(), "python": platform.python_version()}
    if sys.platform == "darwin":
        for key, name in (("machdep.cpu.brand_string", "cpu"), ("hw.memsize", "memory_bytes")):
            p = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True)
            info[name] = p.stdout.strip()
    info["ffmpeg"] = run(["ffmpeg", "-hide_banner", "-version"]).stdout.splitlines()[0]
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="a new or empty folder, outside the repository")
    ap.add_argument("--frames", type=int, default=48)
    ap.add_argument("--backend-path", help="the realesrgan-ncnn-vulkan program or its folder")
    ap.add_argument("--backends", default="lanczos,auto", help="comma-separated: lanczos, auto, realesrgan")
    ap.add_argument("--skip-4k", action="store_true", help="leave out the 1080p→2160p case (the slowest)")
    a = ap.parse_args(argv)
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise SystemExit("ffmpeg and ffprobe are needed; this script installs nothing")
    out = Path(a.out).expanduser()
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    rows, started = [], time.time()
    for name, tsize, ssize, target, audio in CASES:
        if a.skip_4k and target == "2160p":
            continue
        key = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        t, s = out / f"{key}-truth.mkv", out / f"{key}-source.mp4"
        truth(t, tsize, a.frames, audio)
        source(t, s, ssize, audio)
        for backend in a.backends.split(","):
            o = out / f"{key}-{backend}.mp4"
            cmd = [sys.executable, str(HFD), "upscale", str(s), "--out", str(o), "--target", target,
                   "--backend", backend] + (["--backend-path", a.backend_path] if a.backend_path else [])
            p = subprocess.run(cmd, capture_output=True, text=True)
            try:
                r = json.loads(p.stdout)
            except json.JSONDecodeError:
                r = {"status": "error", "error": p.stderr.strip()[-400:]}
            row = {"case": name, "backend_asked": backend, "status": r.get("status"),
                   "method": (r.get("method") or {}).get("kind"), "model": (r.get("method") or {}).get("model"),
                   "scale": (r.get("method") or {}).get("model_scale"), "seconds": r.get("seconds_total"),
                   "seconds_per_frame": r.get("seconds_per_frame"), "peak_mb": r.get("peak_child_memory_mb"),
                   "bytes": r.get("output_bytes"),
                   "checks_ok": all(c["ok"] for c in r.get("checks") or []) if r.get("checks") else None,
                   "error": r.get("error")}
            if r.get("status") == "ok":
                row.update(psnr=metric(o, t, "psnr"), ssim=metric(o, t, "ssim"),
                           temporal_psnr=metric(o, t, "temporal"))
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    result = {"measured_at": time.strftime("%Y-%m-%d"), "frames": a.frames, "machine": machine(),
              "minutes": round((time.time() - started) / 60, 1), "rows": rows,
              "note": "metrics against the synthetic truth: PSNR and SSIM favour a soft guess over a sharp one that is "
                      "slightly off, and the AI erases the grain the truth carries (rniedson/hfd#59)"}
    (out / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = ["| Case | Method | Time (s) | s/frame | Peak MB | Output | PSNR | SSIM | Temporal PSNR | Checks |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        method = (f"{r['method']}: {r['model']} ×{r['scale']}" if r.get("model") else r.get("method")) or r["status"]
        md.append(f"| {r['case']} | {method} | {r['seconds']} | {r['seconds_per_frame']} | {r['peak_mb']} | "
                  f"{round(r['bytes'] / 1e6, 2) if r.get('bytes') else '–'} MB | {r.get('psnr')} | {r.get('ssim')} | "
                  f"{r.get('temporal_psnr')} | {'all passed' if r['checks_ok'] else r.get('error') or 'failed'} |")
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"results": str(out / "results.json"), "minutes": result["minutes"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
