# Lab 040 — Visual Studio Developer Alpha: clean distribution and real handoff

**Developer alpha, not another autonomous recognition benchmark.** A new isolated developer-agent proxy, using only the packaged README and visible task descriptions, installed the runtime from a compact source ZIP, operated two original editors through actual screenshot-selection / plan-review controls, revised the chart's work, and handed actual final visible chart evidence into a separate native packing-sheet task. Both native files scored exactly; the frozen original strict native+chronology score is **1/2**, not 2/2. We preserved a real developer export warning and a strict label-schema failure, then prepared a revised release addressing each without replacing the original trial.

## Download the final source alpha

[**FoveaFinch Visual Studio Developer Alpha source ZIP**](artifacts/FoveaFinch-Visual-Studio-Developer-Alpha-source.zip) · [Quickstart / explicit own-provider setup](ALPHA_QUICKSTART.md) · [Dependency and editor locks](release-lock/) · [Third-party notices](ALPHA_THIRD_PARTY.md).

- Final tested release source revision: **8642b467811cd9e034f1195cfa4f62912cc4fb45**
- 176,700 bytes, 71 exact source/manifest entries; SHA256 **39d855530d031cc0a9c3131a89220a1a79327c50e13ffd0d78371fdea9055e56**.
- Two separate source archive builds from exact Git objects produced identical ZIP bytes. [Receipt](artifacts/bundle-receipt.json), [source manifest](artifacts/verified-source-manifest.sha256), [source integrity check](artifacts/reproducibility-check.json).
- Windows x64, CPython 3.13, installed Edge and Chrome. CPU-local OCR and bounded native editor operations; no private provider required or separately downloaded decision model. Original upstream apps and local OCR dependencies are obtained separately; no editor bundles, package archives, user files or private model configuration in source ZIP.

Extract into a **fresh writable folder**, run Setup-FoveaFinch-Visual.cmd, then Open-FoveaFinch-Visual.cmd; --app jspaint selects the other app. No global package, Python, browser or system installation. The actual tested final isolated directory is already installed on the development machine. Only when explicitly opting in can a separately configured authorized loopback text Max model propose new work; no model call is needed for either local editor.

## 1. New online installation from source, and final offline reinstall

Original candidate source frozen at **401582bdb9272edf4cc08cd8333cfdac5c40fda2** ([historical original candidate ZIP](artifacts/original-candidate-source.zip), **e66b4c85a0bbf1976d14943da634b2351a844c03f0cccbf8fdc13991ce82f993**; retained solely for exact reproduction). A separate developer-agent with no prior project history approved the actual fresh source extraction and independently ran the shipped setup command without existing development venv, app package cache, or a configured model. The installer records source manifest, each actual official artifact and its pinned digest, extracted app file hashes, isolated dependency versions and actual setup time. Python and installed browsers were prerequisites on this Windows computer.

| First original candidate fresh online setup | Actual measured |
|---|---:|
| Source archive | 166,201 bytes / 66 entries |
| Source files verified before installation | 65 |
| Explicit pinned package/editor artifacts retrieved | 30 / 226,403,332 bytes |
| Aggregate individual HTTPS fetch time | 124.750s |
| Venv creation | 7.353s |
| Pinned build tool install | 6.185s |
| Exact dependency install | 19.650s |
| Full final file/package verification | 45.732s |
| Full installer including verification | **208.720s** |
| Independent developer proxy setup command wall | 210.314s |
| Independent subsequent --verify | 6.663s |
| Installed Python packages / verified extracted editor files | **28 / 6,145** |
| Isolated install footprint, excluding user outputs and already-installed browsers | approx. 875 MB |
| Network requests by verification / actual planner requests | **0 / 0** |

[Original full install receipt](evidence/install/installation-receipt.json), [measured installation summary](evidence/install/summary.json), [independent original installation/operator evidence](evidence/handoff/operator-evidence/).

The installer resolves nothing from live version selectors: exact package versions, official per-artifact SHA256, explicit trusted hosts/redirect boundaries and two editor archives were locked. Pinned upstream sources are original draw.io v32.3.0 Apache-2.0, and original JS Paint v1.1.0 MIT commit bd7ae78e33405b1b0632a9c6e6aeb5afc96575fa. The development venv previously had two overlapping OpenCV distributions; the released dependency graph pins only the actually used headless OpenCV 5.1.0.95. Official RapidOCR dependency ANTLR 4.9.3 has only a source distribution; the exact hash was verified and its pure-Python build used pinned local setuptools/wheel without online build dependencies. Two documented ancillary Tracky Mouse website symlinks in the official JS Paint ZIP were skipped, not created. No automatic retry, package source substitution or global installation. Lock preparation separately fetched official package metadata and one 25.3MB JS Paint archive to establish its exact archive hash; those preparation bytes are not part of measured independent installer bytes.

After the developer-visible issue below, the **final revised source ZIP** was independently extracted into a second pristine directory and run through the documented disconnected setup path, with an explicit package directory containing the same newly acquired, SHA-verified original official files (not older development caches). This prevents another unnecessary 226 MB network transfer.

| Final revised alpha, independent fresh offline install | Measured |
|---|---:|
| Exact source archive | 176,700 bytes / 71 entries |
| Explicit verified local install artifacts | 30 / 226,403,332 bytes |
| Actual setup plus full verification | **81.894s** |
| Exact installed dependency versions / editor file hashes | **28 / 6,145** |
| Installer network requests or bytes | **0 / 0** |
| Model requests | **0** |

[Final exact installation receipt](evidence/final-install/installation-receipt.json), [summary](evidence/final-install/summary.json). The final package used the same locked archives and fresh venv, not the original venv; both setups verified the extracted source manifest. Neither installed or updated a user's normal browser. Package-archive checksums plus installed version and pip consistency were checked; this is not a formal security audit of every dependency file. The installer verifies every app extraction file and includes local CPU OCR provided by RapidOCR.

## 2. Original actual two-app handoff (unchanged frozen result)

[Independent visible task packet](handoff/README.md), [author manifest](handoff/AUTHOR_FREEZE.sha256), SHA256 **8e0c3dc54e2afad4348200fb7823a6b5a511dab118a3b91b8f622acede83aafd**. The compact original source contained only the new visible user tasks and original synthetic starters, no scorer or rubric. The independent developer-agent proxy read that README and visible tasks, not SDK implementation, old trial logs, hidden native input state or scorer answers. It used its own isolated browser UI-driving helper, selecting actual visual targets and supplying typed manual proposals; it is not a physical human participant.

| Original frozen handoff | Exact native artifact | Strict native + chronology | Actual physical edits |
|---|---:|---:|---:|
| Venue kit chart (draw.io) | PASS | PASS | 4 |
| Packing status sheet (JS Paint) | PASS, 0 differing native RGB pixels | **FAIL** | 4 |
| Total | **2/2** | **1/2** | **8 verified** |

[Diagram locked score](evidence/handoff/diagram/score.json) · [Raster locked score](evidence/handoff/raster/score.json) · [Actual operator receipt](evidence/handoff/operator-receipt.json) · [Complete measured summary](evidence/handoff/measured-summary.json).

In draw.io, the required first rename was actually finished and verified. The explicit external revision retained two literally unchanged queued rename tickets and revoked the old Cart rename; a new explicit operation changed another card. Four physical renames passed exact native geometry/style/labels and both real directed attached arrows. The standalone original native Save output is present and verified SHA256 **7c9214def9421e7083ef9562ac76a6977584539601d5d24ad6cda235db48dfd3**, 2,514 bytes. However, **the original panel reported "Native export not verified: ContractError" and the independent developer did not capture the separate browser download**. This is not an original panel export pass. The post-Save current frame could not be re-observed; the actual local native Save receipt was valid and the actual frame download was the last verified final chart, not a claimed new post-Save current screenshot.

[![Actual downloaded final chart](evidence/handoff/diagram/handoff-source.png)](evidence/handoff/diagram/session/actual-output.drawio)

The actual downloaded chart PNG and final verified rename after.png are **byte-identical** SHA256 b34d58c0799582f51207676701011f3b4b3a4633784e3b1696b4520bfd6fb1f9 (74,316 bytes). The actual native source Save finished, then the screenshot was downloaded 894.157ms later. The developer-agent actually reviewed all five displayed labels and visible arrows, independently verified the last-chart image, recorded confirmation 16.055s after screenshot download, opened a separate actual JS Paint session, read the distinct packing-sheet instruction and determined its explicit marking scope from the final chart image and general user-visible READY/REPAIR/HOLD rule. The first destination physical stroke occurred 81.864s after recorded visual handoff confirmation. No source XML or native file internal data fed the controller, no precomputed raster answer supplied. An independent post-lock scorer confirmed those source receipts and the actual image.

[![Actual packing sheet finished through native editor](evidence/handoff/raster/final-native-screenshot.png)](evidence/handoff/raster/session/actual-output.png)

All four actual raster fills passed native macro proof. The developer's visible RGB audit changed exactly 14,400 intended canvas pixels and zero unintended pixels; Cart HOLD stayed white. Independent native raster scorer confirmed **zero total or nonstatus differences** against the frozen expected result. Separate browser native PNG download actually captured and byte-identical SHA256 **061ccd0a33c261cfb781ab6b6d0fd58f6d8061a8199b4c88e4827027f68de772**, 22,426 bytes.

**Why the strict raster chronology failed:** the independent developer used the visible confirmation label convention "Stand STATUS", "Case STATUS", etc., whereas the exact frozen mark chronology requires the item names alone (Stand, Case, Lamp, Cable). The actual strokes and native result are right, but the frozen strict operation-label multiset is not exact. Score failure "Actual physical mark scope mismatch." preserved; no retrospective renormalization, rubrics edits, or result replacement. The final released README clarifies that the selected box identifies the status region while the visible label field must contain the item name alone. No rerun of the full measured handoff was used to improve the original denominator.

### Actual independent onboarding and effort, not human response data

Actual command-invocation setup start to final editor exit: **526.350s**, including installer and verifier, developer-agent reasoning, visible interaction/harness preparation and tool latency. Actual first app launch to final app exit: 287.110s, comprising chart proxy session177.660s, separate raster proxy session77.542s and inter-app review/receipt actions. Actual five chart target-review→confirmation interactions total3.428s; four raster target interactions total2.720s, excluding independent reasoning before those timestamps. The first chart action to revision receipt was49.474s: the old second action had not started, but this is not a real-time deadline study, and we do not pretend the developer-agent's tool overhead was an instantaneous user reaction. The separate developer harness itself encountered a standard-library filename collision, a timestamp helper collision and two panel selector timeouts before actual approved input; these were corrected in the developer's test harness, not concealed as product successes. Preserved original receipt includes all failures.

No physical user, human response study, efficiency advantage over manual editing, proprietary decision intelligence, or distinct layered scheduling superiority was established in this phase. Both original sessions closed; zero actual high-level text model calls. Native user screenshots and exact output files are available, but this independent onboarding run did not record a full video. See [earlier actual Max overlap and uncut recordings](../visual39/RESULTS.md) for separate Stage39 evidence; those results are not this offline run.

## 3. Concrete release correction and separate acceptance

The actual native chart Save existed, but the original implementation incorrectly treated a failed post-Save current screenshot as an unverified native export. Revised candidate separates (i) actual ordinary native Save and checked native bytes, (ii) browser download verified by byte count and SHA256, (iii) current post-Save native frame availability. An authenticated user can download the same verified saved native file again using **Download saved native**, without issuing another Save. A bounded read-only post-Save current frame check may fail; that is explicitly a last-verified-frame-only state with new input revoked, not a claim of present current pixels. New README clarifies exact item-name confirmation labels. Separate synthetic regressions test Save failure, real verified file despite unavailable post-Save frame, stale authority revoke, exact repeated download integrity, transient current view return, and distinction between freshly reobserved and historical frame.

Original frozen scores, logs, actual downloaded screenshot and native artifacts remain unchanged. Revised source ZIP was installed fresh and tested separately; do not count release acceptance as an additional original benchmark trial.


Final clean developer-agent **separate export acceptance passed both apps**, with one actual verified native edit each and one actual native Save request each. All 103 final offline guard, ledger, export and configuration tests passed. Independent command timings: fresh offline setup 83.577s inclusive, independent verification 6.669s, tests 4.173s inclusive (unittest reported 1.435s). [Actual final operator receipt](evidence/final-acceptance/final-acceptance-receipt.json).

| Separate revised release acceptance (not original benchmark) | Real edited native artifact | Actual browser downloads | Post-Save view |
|---|---|---|---|
| Original draw.io: Stock Check → Safety Review | verified 2,538-byte editable .drawio | automatic + explicit saved-native download byte-identical to actual Save, one Save | **last verified frame only**; three actual bounded re-observations all returned ContractError |
| Original JS Paint: Pine Chair → green | verified 28,515-byte PNG | automatic + explicit saved-native download byte-identical to actual Save, one Save | fresh current frame actually re-observed |

The real draw.io post-Save unavailable condition occurred **naturally again** in the final clean release, not an injected fake fault. Native Save and both actual browser downloads have identical SHA256 **ff7098e67575ecf5da7fc1d34382942921c9eef91d6e9a291079d11aebb135c6**. New panel correctly reports verified downloadable native file and explains that post-Save current view cannot be re-observed, cancels new work, and labels **Download last verified frame**. The downloaded historical PNG matches the last real verified macro after.png byte-for-byte, SHA256 277530fb2413172aba069a59a5cfeaedadce473bd175e4c3b30dd04e85c0c939. No second native Save for explicit download; no current-frame success claimed. Original source's warning persists in its own immutable record.

[![Actual revised panel after natural unavailable post-Save view](evidence/final-acceptance/drawio/post-save-panel.png)](evidence/final-acceptance/drawio/session/actual-output.drawio)

Actual JS Paint accepted exact visible item name Pine Chair, one pure green mark, precisely 3,600 changed target/canvas pixels and zero unintended canvas changes by the independent visible audit. Native PNG and both browser downloads identical SHA256 **1e9048aacef506aa67ab2747b047c7a51f310c40d8a1a7e2f4d5bc45dbd4f768**. This time post-Save current view was actually reobserved, not historical. Both final sessions closed with no session error or actual high-level model calls. [Draw.io final actual log](evidence/final-acceptance/drawio/session/session-log.json) · [JS Paint final actual log](evidence/final-acceptance/jspaint/session/session-log.json) · [Final actual current native screenshot](evidence/final-acceptance/jspaint/actual-frame.png).

An **independent post-lock peer** compared both actual single-edit native artifacts with their declared public synthetic starters, checked all three native copies and the separate actual session logs, reverified original handoff locks/scores unchanged, and confirmed exact intended one-operation native outcomes. In draw.io the sole rename changed; all existing positions, styles and both attached directed arrows stayed exact. In JS Paint only the intended 3,600 green pixels changed. Two separate export acceptance results, not the original handoff measurement. [Independent acceptance receipt](evidence/final-acceptance/peer-acceptance.json), SHA256 a51a298872a5cf50087c6be8eb5b58bf1c6a06afcc3a95d2daa9091e255fe506.

No new actual model request was made to validate the alpha; the original Stage39 actual Max results remain separately available. Six additional pure configuration tests accepted explicit loopback configuration with redacted repr and rejected external endpoints, embedded credentials, missing key, excessive cap and URL-like public name without making any network call. The optional provider example is user-authorized and not bundled; actual availability depends on your provider. The 103 clean final tests include the previous 91 guards/ledger, six new export-split tests and six pure provider configuration tests. No production security, full autonomy or real-human usability guarantee.

## 4. Developer readiness decision, reproduction and remaining limits

**Ship this small source artifact as a supervised Developer Alpha.** The final exact source ZIP can install from the released sources without prior project caches or private configuration, as proved by the original online candidate and exact final disconnected reinstallation from the newly fetched pinned package archives. It made and exported native files through actual UI in both original apps. The independently authored real handoff demonstrated meaningful use but did not reach strict 2/2 due to label convention. Export now confirms the actual downloadable native bytes independently of a fresh view; the natural historical-frame condition is handled rather than concealed or misreported as fresh observation. The original candidate is available only for evidence of the observed failure, not the recommended install.

To independently verify source ZIP, declared package hashes, recorded setup, original exact native scores and revised browser-download evidence **without network or model requests** from a complete repository checkout:

~~~powershell
python -m foveafinch_visual.verify40
python -m unittest foveafinch_visual.test_safety foveafinch_visual.test_export foveafinch_sdk.test_ledger foveafinch_sdk.test_model_config -q
python foveafinch_visual/build_release.py --ref 8642b467811cd9e034f1195cfa4f62912cc4fb45 --out proof/independent-alpha-source.zip
~~~

The offline verifier checks the immutable released evidence and recorded install receipts; it does not retrieve package downloads or pretend to re-run native UI. The exact source ZIP's own setup command verifies its manifest. Existing user setup on other hardware/OS/Python versions, normal default-browser foreground opening (suppressed in the actual isolated tests to protect the user's desktop), actual physical human workflow cost, broad application generalization, and current view availability after every native Save remain outside this narrow validated result.

Original raw evidence and install receipt are retained locally and published here. All test editor sessions closed. After independent score and final fresh reinstallation were verified, only redundant owned original clean-install venv, extracted editor files, and local downloaded package duplicates were removed (about 874 MB); the final freshly installed alpha and exact fresh package cache remain ready to use. [Cleanup receipt](evidence/cleanup.json). No pre-existing developer workspace was removed.

**Next:** stop repetitive autonomous recognition/benchmark tuning. Let actual developers try this alpha, report concrete task friction, setup failures, ambiguous visual labels or operation needs, and measure ordinary human total time and useful native output. Only if a concrete user workflow really requires a wider skill or a distinct high-level decision/fast-local-control advantage should another independently scoped experiment be undertaken. FoveaFinch has not defeated Skydive or an equally capable direct asynchronous scheduler.
