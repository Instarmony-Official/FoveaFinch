# Third-party components

The distributed demo code, synthetic paper-bird artwork and screenshot/recording of that demo are original to FoveaFinch. No third-party model, training data, game assets, typeface or music is included in Git.

Optional downloads: [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca) and [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/tree/cdbee75f17c01a7cc42f958dc650907174af0554), published by Qwen. Each pinned repository includes its own Apache-2.0 LICENSE. `fetch_model.py` retrieves that file beside the optional weights; their terms and original notices remain applicable. Download uses pinned public HTTPS sources and validates final file hashes/sizes. No credentials or model-hub login are needed.

Runtime/dev tools are installed separately under their upstream licenses: [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE), [Transformers](https://github.com/huggingface/transformers/blob/main/LICENSE), [Playwright](https://github.com/microsoft/playwright/blob/main/LICENSE), Chromium/your selected browser, and optional FFmpeg for encoding. They are not distributed by FoveaFinch. The page uses the viewer's system fonts.

Optional Lab 004 feasibility investigation fetched the official portable [llama.cpp b13741](https://github.com/ggml-org/llama.cpp/releases/tag/b13741) ZIP (MIT) and only part of the pinned [Qwen3-8B Q6_K GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/6a569868d07d3bd59e8b97fb001bf8c0b254bb20) checkpoint (Apache-2.0). Neither is distributed in Git; the incomplete weight was not loaded and no result is attributed to it.
