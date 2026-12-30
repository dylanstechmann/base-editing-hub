# Live GPU Whole-Genome Off-Target Wave Summary (§3.1)

- **GPU:** Tesla T4 (14.56 GB VRAM, PyTorch 2.14.1+cu130, CUDA 13.0)
- **Stage A (`hg38` parity, `NGG`, 1 guide):** `parity_ok=True`, 290/290 hits, **264.3219 s** (**17.19×** faster than 4,544 s CPU-on-A100 baseline)
- **Stage B (`hg38`, 24 human loci × 6 PAMs × ≤4 mm + 1 bp DNA/RNA bulges):** 8336.38 s across 3,088,286,401 bp
- **Stage C (`T2T-CHM13v2.0`, benchmark + 24 human loci × 6 PAMs × ≤4 mm + 1 bp bulges):** 10371.60 s across 3,117,292,070 bp (benchmark Δ -3 hits)
- **Stage D (Rice `IRGSP-1.0`, 2 rice loci × 6 PAMs × ≤4 mm + 1 bp bulges):** 431.99 s across 373,870,564 bp
