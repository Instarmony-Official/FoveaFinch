"""Actual local model batching; no evaluator or expected labels in this module."""

import time, os

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import planner
from pathlib import Path


class Engine:
    def __init__(self):
        self.state = planner.local_model()
        self.tok = self.state["tok"]
        self.tok.padding_side = "left"
        if self.tok.pad_token_id is None:
            self.tok.pad_token = self.tok.eos_token
        self.model = self.state["model"]
        self.batches = []
        if Path(self.state["path"]).name != "Qwen3-4B-Instruct-2507":
            raise RuntimeError("Benchmark requires the pinned 4B checkpoint")

    def run(self, jobs, stage, max_tokens=128):
        """jobs = (case id, system, user); returns actual per-case batch results."""
        import torch

        if not jobs:
            return []
        if self.state["device"].startswith("cuda"):
            torch.cuda.synchronize()
        start = time.perf_counter()
        prompts = [
            self.tok.apply_chat_template(
                [{"role": "system", "content": s}, {"role": "user", "content": u}],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            for _, s, u in jobs
        ]
        enc = self.tok(prompts, return_tensors="pt", padding=True).to(
            self.state["device"]
        )
        width = enc.input_ids.shape[1]
        input_lengths = enc.attention_mask.sum(dim=1).tolist()
        t = time.perf_counter()
        with torch.inference_mode():
            result = self.model.generate(
                **enc,
                max_new_tokens=max_tokens,
                do_sample=False,
                use_cache=True,
                pad_token_id=self.tok.pad_token_id,
            )
        if self.state["device"].startswith("cuda"):
            torch.cuda.synchronize()
        generation = (time.perf_counter() - t) * 1000
        suffix = result[:, width:].detach().cpu().tolist()
        eos = self.model.generation_config.eos_token_id
        eos_ids = set(eos if isinstance(eos, list) else [eos])
        eos_ids.add(self.tok.eos_token_id)
        texts = []
        lengths = []
        for seq in suffix:
            end = next((i + 1 for i, v in enumerate(seq) if v in eos_ids), len(seq))
            seq = seq[:end]
            texts.append(self.tok.decode(seq, skip_special_tokens=True).strip())
            lengths.append(len(seq))
        elapsed = (time.perf_counter() - start) * 1000
        bid = len(self.batches)
        out = [
            dict(
                case=job[0],
                stage=stage,
                batchId=bid,
                batchSize=len(jobs),
                raw=text,
                elapsedMs=round(elapsed, 2),
                generationMs=round(generation, 2),
                inputTokens=int(n),
                outputTokens=int(k),
                maxNewTokens=max_tokens,
            )
            for job, text, n, k in zip(jobs, texts, input_lengths, lengths)
        ]
        self.batches.append(
            dict(
                id=bid,
                stage=stage,
                ids=[j[0] for j in jobs],
                batchSize=len(jobs),
                wallMs=round(elapsed, 2),
                generationMs=round(generation, 2),
                inputTokens=sum(input_lengths),
                outputTokens=sum(lengths),
            )
        )
        return out
