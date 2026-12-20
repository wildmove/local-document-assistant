import os
import re
from settings import CONFIG, ROOT

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import numpy as np
import torch
from rank_bm25 import BM25Okapi
from transformers import AutoModel, AutoTokenizer

MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


def chunks():
    for path in sorted((ROOT / "dokumen").glob("*.md")):
        text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
        title, *lines = text.splitlines()
        source = path.stem.split("_")[0]
        if source in CONFIG["include_titles"]:
            lines.insert(0, title.lstrip("# "))
        for line in lines:
            if line.strip():
                yield source, line.strip()


def tokens(text):
    return re.findall(r"\w+", text.lower())


class Index:
    def __init__(self):
        torch.set_num_threads(4)
        opts = dict(revision=REVISION, local_files_only=True)
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL, **opts)
        self.model = AutoModel.from_pretrained(MODEL, **opts).eval()
        self.docs = list(chunks())
        self.lexical = BM25Okapi([tokens(t) for _, t in self.docs])
        self.vectors = self.embed(["passage: " + t for _, t in self.docs])

    @torch.inference_mode()
    def embed(self, texts):
        inputs = self.tokenizer(texts, padding=True, truncation=True, max_length=512, return_tensors="pt")
        hidden = self.model(**inputs).last_hidden_state
        mask = inputs.attention_mask.unsqueeze(-1)
        mean = (hidden * mask).sum(1) / mask.sum(1)
        return torch.nn.functional.normalize(mean).numpy()

    def search(self, question):
        lexical = self.lexical.get_scores(tokens(question))
        semantic = self.vectors @ self.embed(["query: " + question])[0]
        # Reciprocal rank fusion, skipping zero lexical matches.
        scores = np.zeros(len(self.docs))
        for values in (semantic, lexical):
            for rank, i in enumerate(np.argsort(-values)):
                if values[i] > 0:
                    scores[i] += 1 / (5 + rank)
        editions = CONFIG["editions"]
        selected = CONFIG["current"]
        if not re.search(r"cabut|diganti", question, re.I):
            for year, doc in editions.items():
                if year in question or doc.lower() in tokens(question):
                    selected = year
                    break
        excluded = set(editions.values()) - {editions[selected]}
        allowed = [i for i in np.argsort(-scores) if self.docs[i][0] not in excluded]
        return [self.docs[i] for i in allowed[:3]]
