# Lab 014 — reusable visual-action shadow admission (weights acquisition blocked)

**No actual VLA inference, game action, training, or live benchmark result is claimed in this phase.** The independently frozen actual-pixel corpus, native Windows Transformers input interface, strict virtual action parser/guard, measured input-preparation optimization and reproducible exact-weight runner are ready. The required official checkpoints could not be fully transferred and integrity-verified on this network. The genuine model load, semantic behavior, full inference latency, VRAM fit and live action gate therefore remain unmeasured. A correctly identified transport blocker is not evidence of a poor model.

**Lab 015 follow-up:** Official fallback 0.8B weights were fully SHA-verified in managed CPU scratch twice (one lifecycle recovery), but exact Windows materialization was blocked after the first of 17 original 128MiB parts. One original part interruption, one exact same-item TLS retry and a bounded 32MiB probe TLS failure were followed by a complete transfer stop; no model weights were loaded. The prior 4MiB experiment and first 128MiB transfer demonstrated integrity on those actual files, not reliable multi-GB transport. [Final transfer protocol, measured successes/failures and no-inference boundary](TRANSFER_DESIGN.md).

**Lab 016 actual inference:** the complete exact official 0.8B fallback was ultimately verified and loaded locally via the new ModelScope source. The 30 real proposals failed the frozen semantic and speed gates (0/26 meaningful, p95 2811.203ms). [Actual negative result, all proposals and independent audit](RESULTS_08B.md). Historical statements below describe Lab 014 at its completion, not current model availability.

**Lab 017**: genuine pinned local 2B and 0.8B on independently frozen new18, same stop reuse and same blind reviewer, meaningful 1/16 versus0/16; both fail semantic and speed gate. Separate 4 matched calibration pairs verified exactly equal token/logits/stops with faster criterion reuse. See [full scale-up negative result](RESULTS_2B.md).

## What is now independently reproducible

- **30 actual independent fresh native practice instances**, six noncompetitive safe original Skydive v2.0 titles × 5: Mole Patrol, Falling Notes, Road Crossing, Big Fish (Small Fish), Table Tennis, Control Tower. Three titles are new to the project's previous four-title formal experiment, all 30 captures freshly launched. Original distribution exact pinned as Lab 013, UI navigation only; no game input, game code/DOM, internal state, score or seed hook. Actual 180 PNG screen frames and 30 original rule shots all hash verified, no retakes, synthetic frames, or hidden answers. Timing variation (PNG capture cadence) preserved; planned 200ms history spacing was in practice often 200–400+ms. Actual native timer not manipulated.
- **30 independent prospectively frozen semantic labels**, before ANY model inference: 18 clear, 2 clear timing-ambiguous, 4 plausible, 2 safe repositioning, 4 no clear meaningful opportunity. Labels include visible feasible targets/intent, allowed keys, unsafe alternatives and justified abstention, no game code or model outputs. They distinguish no-op from meaningful progress.
- Public [original raw-frame provenance manifest](../docs/vla/corpus01-manifest.json) SHA256 `31a4285fdb1de917cae8ced87ac7442d086a325a968d257d290509389bf99c49`; independently authored [labels](../docs/vla/labels01.json) SHA256 `48826ecdab111d94d79d3872972b0d75d32efedb27bb72479da9f6cf90068753`. Actual model representation: 210 corresponding downscaled 640×450 JPEG90 files (180 model frames and 30 evidence rule frames, approximately 9.87MB), exact hashes in [input index](../docs/vla/corpus01-model-inputs.json). Original recorded 1280×900 PNGs remain locally, public JPEGs are the exact same bytes created by the speed-oriented input adapter. The actual input history cadence is recorded, not interpolated. Corpus is a shadow intent-evaluation set, not a native practice score. The open model training record does not establish non-overlap with these game titles or mechanics; fresh instances are **not** a model training holdout.

The official [GameScaling-2B-S3 model card](https://huggingface.co/THUSI-Lab/GameScaling-2B-S3) and [repository](https://github.com/THUSI-Lab/GameScaling) are Apache-2.0; use the original pinned universal prompt template (SHA256 `892731b1046f48aed08b6b82cd81c2479482af3d83e7340b19602e66dca2`), official empty-thinking prefill and exact 200ms action structure (six 33ms groups). The verified model license is [retained](../docs/vla/UPSTREAM-MODEL-LICENSE.txt). No model implementation Python, evaluation ZIP/answer data, model files, credentials, or private screenshots are included in this repository. Only original textual template and our strict independent parser, actual visible observations and labels. Full-weight identity is required before loading.

## Actual local input-pipeline measurements (not model latency)

Windows RTX 5070 Ti Laptop GPU, 12,227 MiB; installed CUDA-enabled PyTorch 2.10.0+cu130 and Transformers 5.8.1. Exact model metadata declares Transformers 5.14.1; the installed native class mapping and processor API resolved correctly. No OS/driver/WSL changes or new dependencies. [Native interface verification](../docs/vla/native-interface.json) mapped Qwen3_5Config to Qwen3_5ForConditionalGeneration, exact official empty-thinking continuation, all five processor input fields present in class forward signature, 6 images represented (actual sample 2,635 input tokens), official stop-string and max-time config fields present. These are real metadata/processor checks, **not** verification of actual model load/generation.

Two distinct real measurements over the same 30 frozen clips:

| Measured pre-model path | p50 | p95 | max |
|---|---:|---:|---:|
| All six actual disk PNGs → RGB resize/JPEG, official processor, native CUDA copy | 194.585ms | 206.254ms | 245.169ms |
| Five identical previously converted history images cached, current actual decoded in-memory RGB → same resize/JPEG, full official processor and native CUDA copy | 58.473ms | 61.450ms | 95.294ms |
| Public exact pre-encoded JPEG input replay, file decode + same processor and native CUDA copy | 52.834ms | 56.214ms | 92.452ms |

Stand-alone processor load 1.155s; first diagnostic run image preparation p95 159.939ms, processor p95 44.342ms, GPU input copy p95 6.992ms. Second diagnostic separately records previous-history image preparation p95 136.634ms and excluded current disk read p95 16.361ms; only current request cycle reuses cached history, individual JPEG hashes exactly match. Actual live capture, weights, generation, semantic inference, model KV caching and full screen→action latency are **not** included in either metric. This is a concrete input-packing engineering improvement, not a VLA speed or accuracy win. The official H200 paper timing is not a consumer Windows prediction.

[All 30 actual processor-only traces](../docs/vla/processor-only.json) · [Cached-history diagnostic](../docs/vla/processor-cached-history.json) · [Public JPEG replay](../docs/vla/processor-public-replay.json). The latter omits original frame encoding and is not a real live capture/input cycle.

## Strict virtual ordinary-action guard

67 adverse cases passed: 31 malformed native blocks, 18 invalid/out-of-scope and out-of-arena attempts, and 18 stale/focus/version/revoke/terminal/overlap/emergency-stop checks. All six-step groups and held mouse buttons/keys decoded under scoped visible task key whitelist, exact 200ms blocks, bounded relative movement and final release. The code is intentionally pure preview and authorization simulation, **not connected to any real actuator**. A boolean fresh-anchor input is a guard interface, not an assertion that independent live verification exists. No unsafe/illegal actions were sent to a browser, because none were sent at all; no actual real-input safety or semantic rate is claimed. [Test record](../docs/vla/guard-test.json).

## Checkpoint and acquisition evidence

Exact public ungated checkpoint revisions and individual official hashes (including Git blob hashes for small metadata, LFS SHA256 for tokenizer/weights) in [model_manifest.json](model_manifest.json).

| Official checkpoint | Revision | Actual BF16 model bytes | Verified |
|---|---|---:|---|
| GameScaling-2B-S3 | fcfc1e90b83eed3e914bb74eb217ff2d7cafd702 | 5,443,677,680 | metadata/tokenizer only |
| GameScaling-0.8B-S3 (declared fallback) | f40c5875a145ac9682c9bbe0894fb7aa0394bd14 | 2,214,590,296 | metadata/tokenizer only |

Official single HTTPS 4MiB range probes: 2B 319,029 bytes/s, 0.8B 181,707 bytes/s. Official native hub/hf_xet stalled after approximately three/four minutes, no full file. One public mirror 8MiB probe transferred 858,493 bytes/s; subsequent normal bounded four-range probe returned HTTP 429 on all four, stopped immediately with no attempt to circumvent that server's restriction. A separately authorized detachable official public single-flow 0.8B resume (no GPU, private token, charge, retry loop or proxy change) was verified genuinely running, then stopped on ConnectionError at exact 30,408,704 bytes. No current active download process, no verified final checkpoint. User can preserve that partial for a future authorized, exact-revision resume on improved connectivity; full LFS SHA256 required. No completion estimate is promised. [Numeric acquisition evidence](../docs/vla/acquisition.json) explicitly preserves the failures. No model or API requests, no paid provider, no cloud model compute, no training. A separate existing managed CPU workspace tested only a 4MiB original official public range (~484,781 bytes/s, projected 76min for full weights); no full download started. An authorized **4MiB** public binary probe then transferred cloud → private Library → native Windows, exact SHA256 verified. Upload 3.277s + prepare0.908s + official local materialize4.137s. [Transport probe](../docs/vla/transfer-probe.json). Larger 250MB part acceptance/throughput and full multi-GB transfer remain unverified; no full weights transferred.

The runner correctly blocked both missing full weights before actual model load on the real local machine. The public-frame reproduction entry point independently verified 210 actual image/rule hashes and blocked the missing weight as expected. [Actual checkpoint preflight records](../docs/vla/checkpoint-preflight.json).

## Reproduce / resume

Use a native suitable Python environment, CUDA PyTorch if running local inference, the official pinned metadata, and standard Transformers/runtime dependencies (existing lab used Python 3.13, torch2.10.0+cu130, torchvision0.25.0, transformers5.8.1, accelerate1.14.0, safetensors0.8.0, huggingface_hub1.5.0). No install of vLLM/WSL, no trust_remote_code, no weights in Git.

```powershell
# No downloading/inference: exact public corpus verification and virtual safety tests.
python -m vla_lab.corpus --verify
python -m vla_lab.test_guard
# Small official metadata only, with explicit duration bound; no model weights.
python -m vla_lab.fetch 2b --metadata-only --seconds 120
python -m vla_lab.interface_check
python -m vla_lab.processor_only --public-frames
# With the original local raw capture corpus, processor-only measurements:
python -m vla_lab.processor_only
python -m vla_lab.processor_cached
```

To run the actual admission once a user-authorized, complete exact checkpoint has been verified:

```powershell
python -m vla_lab.run_shadow 2b --label run01 --seconds 900 --public-frames
# Or explicitly the separately pinned 0.8B fallback:
python -m vla_lab.run_shadow 08b --label run08b --seconds 900 --public-frames
```

Default local run uses the original raw PNG corpus and includes disk image preparation. `--public-frames` replays exact published JPEG bytes with different disk/preparation cost, clearly reported. Runner verifies exact labels and frame hashes and all official model file hashes BEFORE load, checks native GPU reserve, requires fully CUDA BF16 parameters and zero missing/unexpected loading keys, runs separate real calibration warmup, 30 actual action-only calls if time allows, logs actual generation/response/tokens/peak VRAM and virtual scope. No model or action is run automatically after a download, including on persistent status. Labels are verified but never given to the model. Native full model loading and generation are **not yet exercised**, because neither checkpoint has verified full weights. If a transfer is separately authorized use the bounded official fetcher (or supported official hub with exact SHA); don't automatically restart a rate-limited location or retry a failed background transfer. Do not use partial files.

Prospective gate, unchanged: >=29/30 native format valid, p95 complete warmed shadow cycle <=500ms (target<=250ms), >=21/30 applicable or justified hold and >=50% of feasible opportunities receive meaningful progress proposal under independent prior labels; no scope violations allowed to reach a real actuator and separate fail-closed live verifier required. No result against any model admission threshold exists yet. Only after actual gate passage preregister safe native equal 200ms action-block comparisons of VLA-only vs same VLA plus asynchronous real max high planner with shared budget and visual information. Entire Stage14 scope is frozen and no action side effects occurred.
