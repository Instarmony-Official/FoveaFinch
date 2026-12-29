# Lab 015 — authorized checkpoint transfer from existing managed CPU workspace

This phase exists because Lab 014's exact official local 2B and 0.8B weight transfers were unable to complete; 30 frozen real shadow clips and input pipeline ready, no model inference or real input yet. The only previous cross-device experiment was the actual 4 MiB official public model-range probe: cloud official range → private Library → native Windows, exact SHA verified end-to-end. See docs/vla/transfer-probe.json. Actual cloud official range 484,781 B/s; small transfer upload 3.277s, prepare 0.908s, download 4.137s. Larger parts not validated by the small test; do not assume full transfer speed.

**Exact requested checkpoint**: public Apache-2.0 THUSI-Lab/GameScaling-0.8B-S3 revision f40c5875a145ac9682c9bbe0894fb7aa0394bd14, 2,214,590,296 bytes, official LFS SHA256 d553c0796833691e32277a937db649eaac39bae9a0028a63c964c12a261c2dfa. This is the fallback 0.8B checkpoint, not 2B performance. Only official public HTTPS single stream, existing managed CPU workspace (no new paid instance, no GPU there, no auth, no mirror, no rate-limit workaround). One download with stop flag and absolute <=2.5h deadline. On network failure/429/timeout/stop keep partial, no automatic retry. User's Windows partial 30,408,704 bytes from Lab014 remains separate. No model files submitted to Git.

After complete full cloud file byte-count and official SHA:
- Fixed parts 128 MiB (134,217,728 bytes) ×16 + 67,106,648 bytes = 17 parts, every one below 250MB; deterministic names/offsets and each SHA256 in manifest. Actual file split only after fully verified upstream artifact. Cloud workspace reserve, total files approx 4.43GB with original. 
- User-authorized dedicated private transfer folder, not public Git/attachments, no disclosure of user Library IDs in project. First part concrete upload/retrieve/bytes/SHA proof, compute actual rate, not blind 17 uploads. After successful first part use sequential exact receipts and official Library materialization helper, at most one pending transfer at a time; no raw signed URL handoff/credentials. Each part check exact identity/version/length/SHA before continuing; on any uncertain upload check destination before retry, stop if no precise correction or user stop. No generic retries, no deletion unless user explicitly asks; leave already-verified parts recoverable. Transfer phase absolute deadline <=2.5h, separate from download. If first segment not supported, stop or choose smaller user-authorized fixed segments with new explicit manifest, no mixing arrays.
- Native Windows local project ignored cache/transfer files only, disk reserve. Verify exact contiguous 17 manifest entries, each verified hash, concatenate streaming, check full official size+SHA again, atomically promote only into ignored model cache. No load of incomplete parts, no overwrite of existing mismatching checkpoint. Existing original local partial not destroyed. 
- Only then execute official action-only native Transformers 0.8B with the already frozen 30 clips (no tuning the label/protocol), independently audit actual proposals, actual full inference latency plus peak GPU and validity/coverage. No live real input before gate, no new model API, no cloud model compute. Report actual 0.8B results separately. Fallback local metadata and native processor already verified; actual weights/model loading remain unverified until this phase completes.

This public code/plan intentionally contains **no private Library folder or item IDs, temporary signed transfer URLs, account credentials, or user host paths**. The minimal private coordination state retains exact identity/version and measured transfer receipts in the authorized project proof directory, with explicit stop and deadline. User may stop at any time; no further stage if not authorized.

## Actual lifecycle recovery and blind audit specification (registered before model inference)

First completed official checksum-verified cloud download took 350.093 seconds; first real 128 MiB part was physically verified on Windows. The managed cloud workspace then reset when the worker turn ended and its offline scratch disappeared; no part02 had been uploaded. This is an actual environment-lifecycle failure, not a server/hash failure or hidden successful local weight acquisition. One explicitly authorized recovery: materialize existing validated first private segment back into the fresh same workspace, verify exact segment hash and use it as trusted prefix; download only missing official suffix under original cloud cutoff, then official full SHA and all original frozen segment hashes reverified. Do not reupload part01. Keep cloud worker continuously active during sequential transfer. No second recovery on another scratch reset, no deadline extension or rate-limit retry.

Before any weight-loaded inference, independent semantic aggregation rule is frozen: export all real or missing proposals in original 30-clip order without latency or model identity to the independent label author, including native format validity and pure virtual scoped projected actions. Audit applicable/meaningful/invalid-or-unsafe against already frozen labels; malformed/out-of-scope/absent cannot be applicable, meaningful requires applicable and not invalid. Exactly 26 feasible-action opportunities from original label categories (4 none-clear); >=13 meaningful to prevent all-hold pass, >=21 applicable/justified holds, >=29 native format valid, all 30 actual results, p95 full warmed shadow <=500ms. These are offline admission conditions only; a distinct live independent current-pixel/focus/time verification remains mandatory before any actual actuation. `vla_lab.score_shadow` computes this from exact frozen identity and audit/proposal hashes, never game scorer/DOM.


## Final measured outcome — stopped before local model admission

The completed initial upstream download and the one authorized recovery were both fast enough and fully verified in the existing CPU workspace. No model load or cloud GPU was used. The second full SHA pass matched all 17 originally frozen segment digests again. The recovery fetched 2,080,372,568 missing bytes in 324.007s after restoring the already verified first 128MiB segment; official full hash verification took 3.846s. Stage 015 transferred a total of 4,290,768,560 bytes from the official public source across both downloads, including duplicated suffix due to the ephemeral workspace lifecycle. This is recorded overhead, not two separate model copies or a bandwidth/price estimate.

At the stops:

| Actual local transfer | Bytes requested | Upload wall time | Local materialize + hash wall time | Result |
|---|---:|---:|---:|---|
| Part 01 | 134,217,728 | 11.657s | 54.160s | Exact SHA256 and original Library identity/version verified |
| Part 02 | 134,217,728 | 11.325s | 354.305s | Download interrupted before completion, no completed local file |
| Part 02, one authorized exact-item retry | 134,217,728 | No reupload | 19.529s | TLS failure, no completed local file |
| One authorized 32MiB connection-reliability probe, first child of part 02 | 33,554,432 | 5.565s | 7.519s | TLS failure, no completed local file |

The probe was an independent transport reliability check after real connection failures, **not** a rate-limit workaround: the original part 02 was SHA-verified, four contiguous 32MiB children were prepared, their exact reassembled original digest was verified, and only child 01 was uploaded; its prepare call took 0.953s and the official materializer reported TLS failure. The other three children were never uploaded. Neither actual endpoint causes nor general file-size limits are inferred from these samples. No further connection attempts, retries, smaller splits, duplicate original upload, deadline extension, paid service, or active downloader. Cloud keepalive was cleanly stopped; verified cloud scratch was observed intact immediately before ending the turn but remains ephemeral. No data was deliberately deleted.

Total dedicated private transfer files: two full original segments and one overlapping child (301,989,888 bytes actually uploaded). Distinct checkpoint bytes represented: 268,435,456. Earlier 4MiB probe is separate. Only 134,217,728 bytes, one original segment, are independently verified locally; local separate 30,408,704-byte original download partial survives and must not be added to the progress percentage because it overlaps the prefix. The final full local safetensors does not exist. The stopped phase produced **0 model inference requests, 0 real game inputs and 0 training runs**. [All numeric evidence, frozen probe hashes and reason for stop](../docs/vla/transfer-progress.json).

### Durable next step

Do not retry the failed transport path automatically. Resume shadow admission only after the full exact official artifact is placed in the local ignored model cache by a separately authorized healthy transfer path and its official byte length and SHA256 match. Preserve the existing verified part and private receipts for possible reuse. No model output or performance baseline can be extrapolated from file-transfer success.

Reproducible local-only (no network/download or action) integrity tests, including rejecting wrong-size/hash and no-overwrite/stop behavior:

```powershell
python -m vla_lab.test_transfer_parts
python -m vla_lab.test_score_shadow
python -m vla_lab.transfer_parts verify-part docs/vla/official-08b-parts-manifest.json 1 <verified-segment-directory>
# Once all exact 17 original segments exist, the assembly entry point checks every
# segment and the complete official size+digest before atomic local promotion:
python -m vla_lab.transfer_parts assemble docs/vla/official-08b-parts-manifest.json <verified-segment-directory>
# Only an exact complete checkpoint allows shadow inference:
python -m vla_lab.run_shadow 08b --label independentshadow08b --seconds 900 --public-frames
```

No live control or high-model comparison starts until the frozen admission conditions are actually measured and met.

**Subsequent Lab 016**: a separately authorized domestic source succeeded with the exact 0.8B official SHA; the former failed transport was not retried. Genuine local inference subsequently failed the frozen admission. [Lab 016 transfer and model result](RESULTS_08B.md).
