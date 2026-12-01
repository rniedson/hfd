# Third-party notices

This repository bundles **no third-party program, library or model**. The skill and `hfd.py` are MIT and use the
Python standard library only. The optional local upscaling under way (#58) **calls programs the operator installs on
their own**, as separate executables, and never downloads or installs anything by itself. This file says what those
programs are, under which licences, and how to install them. Every claim links to the source it was read from.

The audit was read on 2026-11-28 (#60), for the backend chosen by measurement in #59. Licences and releases can
change: before relying on this page, open the links again.

## The upscaling backend: Real-ESRGAN NCNN Vulkan

One executable, `realesrgan-ncnn-vulkan`, with its models in a `models/` folder beside it.

| Part | Licence | Source |
|---|---|---|
| Real-ESRGAN (the method, training code and released weights) | BSD-3-Clause | [LICENSE](https://github.com/xinntao/Real-ESRGAN/blob/master/LICENSE) |
| Real-ESRGAN-ncnn-vulkan (the executable's code) | MIT | [LICENSE](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/blob/master/LICENSE) |
| ncnn (the inference library, compiled in) | BSD-3-Clause, with third-party files under zlib, BSD-2-Clause and BSD-3-Clause listed in the same file | [LICENSE.txt](https://github.com/Tencent/ncnn/blob/master/LICENSE.txt) |
| libwebp (image input and output, compiled in) | BSD-3-Clause | [COPYING](https://github.com/webmproject/libwebp/blob/main/COPYING) |
| stb_image, stb_image_write (in the executable's source) | public domain, or MIT at the user's choice | [LICENSE](https://github.com/nothings/stb/blob/master/LICENSE) |
| MoltenVK (Vulkan on Metal, compiled into the macOS executable) | Apache-2.0 | [LICENSE](https://github.com/KhronosGroup/MoltenVK/blob/main/LICENSE) |

How the parts were found:
- The executable's submodules are ncnn and libwebp
  ([.gitmodules](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/blob/master/.gitmodules)).
- The stb headers are in its [`src/`](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan/tree/master/src) folder.
- MoltenVK was identified from the macOS binary itself: it links `Metal.framework`, and its strings name MoltenVK's
  source files.

Commercial use and redistribution are allowed by all of these licences, with their notices kept. This repository
redistributes none of them.

### The model weights: flagged for the maintainer

- **Where they come from.** The `.param`/`.bin` files in the executable's package are ncnn conversions of the
  weights Real-ESRGAN publishes in its [releases](https://github.com/xinntao/Real-ESRGAN/releases). No licence of
  their own was found for the weights: neither a file nor a statement in the
  [README](https://github.com/xinntao/Real-ESRGAN/blob/master/README.md) or the
  [model zoo](https://github.com/xinntao/Real-ESRGAN/blob/master/docs/model_zoo.md). Reading them as covered by the
  repository's BSD-3-Clause is an assumption, not a statement of the author.
- **What `realesrgan-x4plus` was trained on.** DIV2K, Flickr2K and OST, per its
  [training guide](https://github.com/xinntao/Real-ESRGAN/blob/master/docs/Training.md). Those datasets' own terms
  were not reviewed.
- **What `realesr-animevideov3`, the model chosen in #59, was trained on.** Not stated: its
  [page](https://github.com/xinntao/Real-ESRGAN/blob/master/docs/anime_video_model.md) does not name the training
  data.

Whether these weights are fit for an operator's commercial work is the maintainer's decision. The skill will name the
model it used in every report, so the operator can decide too.

### Installing it (macOS, Apple Silicon or Intel)

This is what was installed and measured on 2026-11-28; check the
[releases page](https://github.com/xinntao/Real-ESRGAN/releases) for a newer build first.

- **File:** `realesrgan-ncnn-vulkan-20220424-macos.zip`, from the Real-ESRGAN release v0.2.5.0.
- **Size and checksum:** 51,817,124 bytes, SHA-256
  `e0ad05580abfeb25f8d8fb55aaf7bedf552c375b5b4d9bd3c8d59764d2cc333a`. GitHub publishes no digest for this file: the
  checksum was computed here at download.
- **What the executable is:** a universal binary (x86_64 + arm64), so it runs natively on Apple Silicon. It has an
  ad hoc signature, not a Developer ID, and is not notarized.

```bash
mkdir -p ~/.local/opt/realesrgan-ncnn-vulkan-20220424 && cd ~/.local/opt/realesrgan-ncnn-vulkan-20220424
curl -LO https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-macos.zip
shasum -a 256 realesrgan-ncnn-vulkan-20220424-macos.zip   # must print the checksum above
unzip realesrgan-ncnn-vulkan-20220424-macos.zip && rm realesrgan-ncnn-vulkan-20220424-macos.zip
chmod u+x realesrgan-ncnn-vulkan
```

**Running it:**
- Always pass the models folder as an absolute path:
  `-m ~/.local/opt/realesrgan-ncnn-vulkan-20220424/models`. Run from any other folder without it, the executable
  crashes and prints nothing (seen on 2026-11-28).
- If macOS refuses to open the file (a browser download gets the quarantine mark; `curl` does not), allow that one
  file in System Settings > Privacy & Security > Open Anyway. **Do not disable Gatekeeper** for the whole machine, as
  the package's own `README_macos.md` suggests.
- Linux and Windows have their own zips on the same releases page. They were not tried here.

## FFmpeg and FFprobe: flagged for the maintainer

The skill will run `ffmpeg` and `ffprobe` as separate programs, for frames, resizing, encoding and audio. It ships
none of them.

**Which build carries which licence** (FFmpeg's [legal page](https://ffmpeg.org/legal.html)):
- **LGPL-2.1-or-later:** FFmpeg built without `--enable-gpl` and `--enable-nonfree`.
- **GPL:** a build with `--enable-gpl`, which `libx264` and `libx265` require. It is GPL-3.0-or-later with
  `--enable-version3`.
- **Nonfree, not redistributable:** a build with `--enable-nonfree` (for example with `libfdk_aac`).

**The Homebrew build measured here** (ffmpeg 9.0.2, `ffmpeg -buildconf`, 2026-11-28):
- It is built with `--enable-gpl --enable-version3 --enable-libx264 --enable-libx265`, with no `--enable-nonfree`.
- Homebrew lists its licence as GPL-3.0-or-later.

**What #61 has to decide:**
- An operator who installs FFmpeg with Homebrew has a GPL build.
- The skill does not link to FFmpeg or distribute it. Whether calling a GPL executable that the operator installed
  raises any concern is the maintainer's decision.
- If the pipeline must also work with an LGPL-only build, it cannot rely on `libx264`. On macOS, `h264_videotoolbox`
  is in LGPL builds.
- How to tell the two apart: `ffmpeg -buildconf` shows `--enable-gpl`, and `--enable-nonfree` when a build is
  nonfree. The skill should refuse a nonfree build rather than use it.

## Considered and not used

| Program | Licence | Why not |
|---|---|---|
| Upscayl | AGPL-3.0 ([repository](https://github.com/upscayl/upscayl)) | AGPL: excluded by the design of #58 |
| video2x | AGPL-3.0 ([repository](https://github.com/k4yt3x/video2x)) | AGPL: excluded by the design of #58 |
| realcugan-ncnn-vulkan, waifu2x-ncnn-vulkan | MIT ([1](https://github.com/nihui/realcugan-ncnn-vulkan), [2](https://github.com/nihui/waifu2x-ncnn-vulkan)) | made for anime art; not measured |
| BasicVSR++, RealBasicVSR | Apache-2.0 ([1](https://github.com/ckkelvinchan/BasicVSR_PlusPlus), [2](https://github.com/ckkelvinchan/RealBasicVSR)) | they use neighbouring frames, but need PyTorch; not measured yet (#59) |
