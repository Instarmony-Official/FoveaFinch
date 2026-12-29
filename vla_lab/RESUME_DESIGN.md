# Lab 016 — checksum-pinned domestic checkpoint resume

This phase is a separately authorized **new source investigation and bounded local transfer**, after Lab 015 stopped its failed managed-workspace/Library transport. No restart of that failed transport, no retries of the prior rate-limited public mirror, no user credentials, private tokens, paid service, or GPU for downloading.

The public ModelScope China API (public GETs without account login) provides the same repository:
```
https://modelscope.cn/api/v1/models/THUSI-Lab/GameScaling-0.8B-S3
https://modelscope.cn/api/v1/models/THUSI-Lab/GameScaling-0.8B-S3/repo/files?Revision=master&Recursive=true
```

Actual responses were HTTP 200 with API Code 200. The sole weights file `model.safetensors` is advertised as 2,214,590,296 bytes and SHA256 `d553c0796833691e32277a937db649eaac39bae9a0028a63c964c12a261c2dfa`, matching the pinned official Hugging Face checkpoint revision `f40c5875a145ac9682c9bbe0894fb7aa0394bd14`. ModelScope file revision is **`059f13663ceff3b483d4db78c54a6246f9af706c`**, not the HF commit. The download uses that exact file revision via the official ModelScope file-download URL format; no mutable default branch during transfer. [Official source model card](https://huggingface.co/THUSI-Lab/GameScaling-0.8B-S3) · [ModelScope SDK URL format](https://github.com/modelscope/modelscope/blob/master/modelscope/hub/file_download.py).

[Actual one-MiB verification probe](../docs/vla/modelscope-probe.json): the server returned 206 and exact range `bytes 0-1048575/2214590296`; every byte matched the already checksum-proven local first 128 MiB segment. Total wall1.226s including 1.127s response-header delay. The separate previously interrupted 30,408,704-byte local partial was compared to that full segment and is an identical prefix, so **do not count or download that prefix twice**.

## Transfer method and boundaries

- Ordinary two concurrent HTTP Range requests to the pinned ModelScope public file, shared 4 MiB/s aggregate write pacing, maximum 3h wall/4 attempts per original segment; no new downloads beyond the one exact checkpoint. Existing first 128 MiB exact segment hard-linked into the dedicated ignored segment folder after verification, no prefix re-download except the explicit 1 MiB identity probe.
- Remaining offsets and hashes are precisely the independently frozen full-source [17-part manifest](../docs/vla/official-08b-parts-manifest.json). Each worker retains only its own partial file, with expected identity and durable byte/checkpoint SHA every 8MiB plus on normal interrupt. Resume the next missing byte, verify exact HTTP 206, full Content-Range and identity encoding. Finite backoff on transient interruptions; do not restart after 401/403/429, mismatching hash, unexpected range, invalid checkpoint, explicit stop or deadline. No parallel requests to the previous rate-limited HF mirror. An explicit official-source option is available for a separately authorized healthy path; never auto-switch on rate-limit failure.
- Actual size and original part SHA both gate atomic promotion of each segment, not mere completed HTTP length. Only after all 17 verify, independently verify every original segment again, stream assembly, exact whole official LFS digest and byte count, and atomically promote into ignored local cache. Never overwrite an existing invalid final file or load partial bytes.
- Status records, attempt counts and actual persisted received data measured during transfer. No credentials, user files, proxy details, temporary redirect/signed URLs, private cross-device identifiers, or model weights in Git. A PID lock prevents duplicate run in the same folder; explicit `STOP_DOWNLOAD` and authoritative absolute deadline. No automatic restart. Known existing exact prefix, verified downloaded segments and distinct unverified in-progress bytes reported separately.
- No generic action or benchmark result until the local full model's actual shadow inference is measured against independently frozen admission rules.

## Reproduce

Use existing requests/Python environment, healthy network and authorized local space (>= approximately 23 GB reserve). No automatic background launch or download on clone. The actual project already has the independently verified first part from Lab 015; reconstructing that prerequisite requires exact segment-01 bytes and hash, not an arbitrary partial.

```powershell
# No-network integrity/retry/safety tests.
python -m vla_lab.test_resume_download
python -m vla_lab.test_transfer_parts

# Requires the already verified exact first part at the documented cache path.
# This does not run model inference or input commands.
python -m vla_lab.resume_download --source modelscope --seconds 10800 --workers 2 --mib-per-second 4

# After full official bytes and SHA have independently passed:
python -m vla_lab.run_shadow 08b --label shadow08b --seconds 900 --public-frames
```
11 synthetic no-network tests cover exact range completion, a simulated packet-loss resume at the last persisted byte, verified checkpoint resume, no-rate-limit retry, wrong range and payload hash, wrong partial checkpoint/untracked partial rejection, explicit stop, finite request count and verified existing part reuse. These are transfer tests, not evidence of actual model accuracy or inference latency.

**Final execution:** 515.719s, all 17 exact parts and full official SHA, 2,080,372,568 additional body bytes, 16 successful 206 range requests, zero retry/429. Actual genuine 0.8B native inference followed and did not pass the frozen admission. [All results](RESULTS_08B.md).
