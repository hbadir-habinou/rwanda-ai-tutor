"""Index hybride : BM25 lexical + dense.

Pas de base vectorielle : le corpus fait ~2000 morceaux, soit quelques Mo.
Une recherche exacte en numpy prend des microsecondes, le tout tient dans un
fichier, se reconstruit par un script, et part tel quel dans l'app hors ligne.
"""
from __future__ import annotations
from pathlib import Path
import json
import pickle
import re
import numpy as np


# Mots outils anglais. Sans ce filtrage, BM25 attribue un score eleve a
# n'importe quelle question ("What is the capital of France?") simplement
# parce que "what/is/the/of" apparaissent partout dans le corpus, ce qui rend
# le seuil de refus inoperant.
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can",
    "could", "did", "do", "does", "for", "from", "had", "has", "have", "how",
    "i", "if", "in", "into", "is", "it", "its", "may", "me", "my", "no", "not",
    "of", "on", "or", "our", "should", "so", "some", "such", "than", "that",
    "the", "their", "them", "then", "there", "these", "they", "this", "those",
    "to", "was", "we", "were", "what", "when", "where", "which", "who", "why",
    "will", "with", "would", "you", "your",
}


def tokenize(s: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", s.lower())
    kept = [t for t in toks if t not in STOPWORDS and len(t) > 1]
    return kept or toks      # ne jamais renvoyer une liste vide


class HybridIndex:
    def __init__(self, chunks, embeddings=None, bm25=None, model_name=""):
        self.chunks = chunks
        self.embeddings = embeddings           # (n, d) normalises, ou None
        self.bm25 = bm25
        self.model_name = model_name           # modele d'embedding, pour encoder les requetes
        self._model = None                     # charge paresseusement
        # Vocabulaire du corpus : sert a detecter une question hors programme
        # avant meme de regarder les scores (voir search()).
        self.vocab = set()
        for c in chunks:
            self.vocab |= set(tokenize(c["text"]))

    # -- construction ----------------------------------------------------
    @classmethod
    def build(cls, chunks, embed_fn=None, model_name=""):
        """model_name est obligatoire des lors que embed_fn est fourni : sans lui
        on ne peut pas encoder les requetes au moment de la recherche."""
        from rank_bm25 import BM25Okapi
        bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])
        emb = None
        if embed_fn is not None:
            if not model_name:
                raise ValueError("build() avec embed_fn exige model_name")
            emb = embed_fn([c["text"] for c in chunks])
            emb = emb / np.linalg.norm(emb, axis=1, keepdims=True)
        return cls(chunks, emb, bm25, model_name)

    # -- recherche -------------------------------------------------------
    # Seuils de pertinence absolue. En dessous, on considere que le corpus ne
    # contient pas la reponse et le tuteur REFUSE. Le refus est une
    # fonctionnalite exigee : calibrer ces valeurs avec eval/questions_30.csv
    # et les 25 prompts adverses, puis reporter dans docs/06_redteam_log.md.
    # La COUVERTURE est le signal principal : elle est relative au corpus, donc
    # elle se transpose d'une matiere a l'autre. Les seuils de score, eux, ne se
    # transposent pas : un meme BM25 de 3,9 est faible en physique (111 morceaux)
    # et correct en chimie (63 morceaux). D'ou un plancher de score volontairement
    # bas, qui ne sert qu'a ecarter les cas degeneres.
    MIN_COVERAGE = 0.8   # part des mots de la question presents dans le corpus
    MIN_BM25 = 1.0       # plancher lexical
    MIN_DENSE = 0.35     # plancher dense
    # Verifie a 12/12 sur deux matieres (physique et chimie S3). A recalibrer
    # proprement sur eval/questions_30.csv et eval/adversarial_25.csv, avec la
    # matrice de confusion reportee dans docs/05_evaluation_results.md.

    def search(self, query: str, k: int = 5, alpha: float = 0.5):
        """Renvoie (passages, diagnostic).

        alpha = poids du dense. 0 = lexical pur, 1 = dense pur. Le lexical
        compte beaucoup en physique : 'Archimedes', 'latent heat' doivent
        correspondre exactement.

        Les scores bruts servent a decider du refus ; les scores normalises ne
        le permettent pas, car le meilleur resultat vaut toujours 1.0 meme pour
        une question hors programme.
        """
        toks = tokenize(query)
        # Couverture lexicale : un terme absent du corpus entier est un signal
        # d'hors-sujet bien plus fiable qu'un score, car BM25 attribue toujours
        # une note non nulle des qu'un mot courant correspond.
        coverage = (sum(1 for t in toks if t in self.vocab) / len(toks)) if toks else 0.0

        lex_raw = np.array(self.bm25.get_scores(toks), dtype=float)
        best_lex = float(lex_raw.max()) if lex_raw.size else 0.0
        best_dense = 0.0

        if self.embeddings is None:
            score = _norm(lex_raw)
        else:
            qv = self._embed_query(query)
            dense_raw = self.embeddings @ qv
            best_dense = float(dense_raw.max())
            score = alpha * _norm(dense_raw) + (1 - alpha) * _norm(lex_raw)

        scored_ok = (best_lex >= self.MIN_BM25) or (best_dense >= self.MIN_DENSE)
        in_domain = coverage >= self.MIN_COVERAGE and scored_ok

        top = np.argsort(-score)[:k]
        hits = [(self.chunks[i], float(score[i])) for i in top]
        diag = {"in_domain": in_domain, "coverage": round(coverage, 2),
                "best_bm25": round(best_lex, 3), "best_dense": round(best_dense, 3),
                "unknown_terms": [t for t in toks if t not in self.vocab][:5]}
        return hits, diag

    def retrieve_or_refuse(self, query: str, k: int = 5, alpha: float = 0.5):
        """Renvoie [] quand la question sort du programme : le tuteur refusera."""
        hits, diag = self.search(query, k=k, alpha=alpha)
        return ([] if not diag["in_domain"] else [c for c, _ in hits]), diag

    def _embed_query(self, query: str):
        from sentence_transformers import SentenceTransformer
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        v = self._model.encode([query])[0]
        return v / np.linalg.norm(v)

    # -- persistance -----------------------------------------------------
    def save(self, directory: str | Path, model_name: str | None = None):
        model_name = self.model_name if model_name is None else model_name
        d = Path(directory); d.mkdir(parents=True, exist_ok=True)
        (d / "chunks.json").write_text(
            json.dumps(self.chunks, ensure_ascii=False), encoding="utf-8")
        if self.embeddings is not None:
            np.save(d / "embeddings.npy", self.embeddings.astype(np.float32))
        (d / "bm25.pkl").write_bytes(pickle.dumps(self.bm25))
        (d / "meta.json").write_text(json.dumps({
            "n_chunks": len(self.chunks),
            "dense": self.embeddings is not None,
            "model_name": model_name,
        }, indent=1), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path):
        d = Path(directory)
        chunks = json.loads((d / "chunks.json").read_text(encoding="utf-8"))
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        emb = np.load(d / "embeddings.npy") if (d / "embeddings.npy").exists() else None
        bm25 = pickle.loads((d / "bm25.pkl").read_bytes())
        return cls(chunks, emb, bm25, meta.get("model_name", ""))


def _norm(a: np.ndarray) -> np.ndarray:
    if a.size == 0:
        return a
    lo, hi = float(a.min()), float(a.max())
    return (a - lo) / (hi - lo) if hi > lo else np.zeros_like(a)
