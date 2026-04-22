# 🎬 Intro/Outro Auto-Cutter

A Python tool that automatically detects and removes intros and outros from a batch of video files using **perceptual image hashing**. Ideal for processing series of episodes where the intro/outro is consistent across files.

---

## 🔧 How It Works

1. **Frame Extraction** — Uses `ffmpeg` (with optional NVIDIA CUVID hardware acceleration) to extract every frame from a reference intro/outro video and from each target video.
2. **Perceptual Hashing** — Each frame is hashed using `imagehash` (pHash). This makes comparison robust to minor encoding differences.
3. **Hash Comparison** — The hashes from the reference video are compared against each target video's hashes using a configurable difference threshold.
4. **Timestamp Detection** — Matching frames are mapped back to timestamps to find where the intro/outro starts and ends.
5. **Cutting** — `ffmpeg` is used to cut out the detected segments and save the result to the `out/` folder.

All hashing steps are parallelised using Python's `multiprocessing.Pool`.

---

## 📋 Requirements

### System Dependencies
- [`ffmpeg`](https://ffmpeg.org/download.html) and `ffprobe` must be installed and available on your system `PATH`.
- **Optional:** An NVIDIA GPU with CUDA for hardware-accelerated frame extraction (`h264_cuvid`). Falls back to CPU decoding if unavailable (edit the `ffmpeg` command in the script).

### Python Dependencies

Install via pip:

```bash
pip install -r requirements.txt
```

| Package      | Purpose                          |
|--------------|----------------------------------|
| `Pillow`     | Opens frames as images           |
| `imagehash`  | Perceptual hashing (pHash)       |
| `numpy`      | Splits workload for multiprocessing |

---

## 🚀 Usage

```bash
python intro.py
```

The script is fully interactive — it will guide you through each step with prompts.

### Step-by-Step Prompts

| Prompt | Description |
|--------|-------------|
| `Generate comp hashes from other videos?` | Auto-generate reference hashes by comparing two known episodes |
| `Rehash Intro/Outro comp Video?` | Re-extract and hash the reference intro/outro video |
| `Rehash Videos?` | Re-extract and hash all target videos |
| `Recompare hashes Videos?` | Re-run the hash comparison against the reference |
| `Recompare Frames Videos?` | Re-map matched hashes back to frame numbers |
| `Automatically Cut Videos?` | Run the actual video cutting step |
| `Difference` | Hash distance threshold (lower = stricter match, e.g. `5`) |
| `Threads` | Number of parallel worker processes |
| `Video Name` | Filename pattern — use `#$#` as a placeholder for the episode number (e.g. `episode_#$#.mp4`) |
| `Video Start/Max Number` | The range of episode numbers to process |

---

## 📁 Directory Structure

The script automatically creates and manages the following directories:

```
.
├── intro.py
├── requirements.txt
├── temp/               # Temporary files for ffmpeg concat
├── out/                # Final cut videos
├── out_frames/         # (Reserved)
├── tmp_frames/         # Extracted frames from target videos
├── comp_tmp_frames/    # Extracted frames from reference video
├── vid_hashes/         # Saved frame hashes for each video
├── same_vid_hashes/    # Matched hashes per video
└── same_vid_frames/    # Matched frame indices per video
```

Intermediate hash data is stored as `.data` files (Python `pickle` format) so individual steps can be re-run without redoing everything from scratch.

---

## ⚙️ Configuration Tips

- **Hash difference threshold:** A value of `3`–`8` works well for most content. Increase it if matches are missed; decrease it to reduce false positives.
- **Threads:** Set to the number of CPU cores available for best performance.
- **Hardware acceleration:** The script uses `h264_cuvid` for GPU-accelerated decoding. If you don't have an NVIDIA GPU, replace `h264_cuvid` in the `ffmpeg` commands inside the script with a software decoder or remove the `-c:v` flag entirely.
- **`#$#` placeholder:** The video name pattern uses `#$#` to represent the episode number. For example, `show_S01E#$#.mkv` with start=1, max=12 will process episodes 1 through 12.

---

## 📝 Notes

- The script is designed for **Windows** (uses `temp\list.cmd`, backslash paths in ffmpeg calls). Adapting it for Linux/macOS requires updating path separators and the batch file logic in `cutVideo()`.
- All intermediate data is persisted to disk, so you can run each phase independently by answering `n` to steps you've already completed.
