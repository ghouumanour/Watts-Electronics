from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

from ai_engine.llm.provider import get_llm_provider, synthesize_grounded_response
from ai_engine.rag.embeddings import LocalHashingEmbeddingProvider
from app.core.config import get_settings
from app.db.models import RagChunk, RagDocument


def chunk_markdown_text(content: str, max_chars: int = 550, overlap: int = 80) -> list[str]:
    sections = re.split(r"\n(?=#{1,3}\s+)", content.strip())
    chunks: list[str] = []
    for section in sections:
        sec = section.strip()
        if not sec:
            continue
        if len(sec) <= max_chars:
            chunks.append(sec)
        else:
            start = 0
            while start < len(sec):
                end = min(len(sec), start + max_chars)
                chunks.append(sec[start:end].strip())
                if end == len(sec):
                    break
                start = max(0, end - overlap)
    return [c for c in chunks if len(c) >= 20]


class RagService:
    """Retrieval-Augmented Generation service using pgvector (PostgreSQL) or cosine fallback."""

    def __init__(self, docs_dir: str | Path | None = None) -> None:
        settings = get_settings()
        self.settings = settings
        self.docs_dir = Path(docs_dir or settings.RAG_DOCS_DIR)
        self.embedder = LocalHashingEmbeddingProvider()

    def index_demo_documents(self, db: Session, force_reindex: bool = False) -> dict[str, int]:
        if not self.docs_dir.exists():
            raise FileNotFoundError(f"Répertoire RAG introuvable : {self.docs_dir}")

        if force_reindex:
            db.query(RagChunk).delete()
            db.query(RagDocument).delete()
            db.flush()

        files = sorted(self.docs_dir.glob("*.md"))
        docs_added = 0
        chunks_added = 0

        for md_path in files:
            doc_key = md_path.stem
            existing = db.query(RagDocument).filter(RagDocument.doc_key == doc_key).first()
            if existing:
                continue

            raw_text = md_path.read_text(encoding="utf-8")
            first_line = raw_text.splitlines()[0] if raw_text.splitlines() else doc_key
            title = first_line.lstrip("# ").strip()

            doc = RagDocument(
                doc_key=doc_key,
                title=title,
                category="demo_documentation",
                source_path=f"demo/docs_rag/{md_path.name}",
                is_sanitized_demo=True,
            )
            db.add(doc)
            db.flush()
            docs_added += 1

            pieces = chunk_markdown_text(raw_text)
            vectors = self.embedder.embed_texts(pieces)
            for idx, (chunk_txt, vec) in enumerate(zip(pieces, vectors)):
                db.add(
                    RagChunk(
                        document_id=doc.id,
                        chunk_index=idx,
                        content=chunk_txt,
                        embedding=vec,
                    )
                )
                chunks_added += 1

        db.commit()
        return {
            "documents_total": db.query(RagDocument).count(),
            "chunks_total": db.query(RagChunk).count(),
            "documents_added": docs_added,
            "chunks_added": chunks_added,
        }

    def retrieve(self, question: str, db: Session, top_k: int | None = None) -> list[dict[str, Any]]:
        if db.query(RagChunk).count() == 0:
            self.index_demo_documents(db)

        k = top_k or self.settings.RAG_TOP_K
        q_vec = self.embedder.embed_query(question)
        dialect = db.bind.dialect.name if db.bind is not None else "sqlite"

        results: list[dict[str, Any]] = []
        if dialect == "postgresql":
            vec_literal = "[" + ",".join(f"{x:.6f}" for x in q_vec) + "]"
            sql = text(
                """
                SELECT rc.id, rc.chunk_index, rc.content, rd.title, rd.source_path,
                       1.0 - (rc.embedding <=> CAST(:qvec AS vector)) AS similarity
                FROM rag_chunks rc
                JOIN rag_documents rd ON rc.document_id = rd.id
                WHERE rd.is_sanitized_demo = TRUE
                ORDER BY rc.embedding <=> CAST(:qvec AS vector)
                LIMIT :limit_k
                """
            )
            rows = db.execute(sql, {"qvec": vec_literal, "limit_k": k}).fetchall()
            for r in rows:
                results.append(
                    {
                        "chunk_id": r.id,
                        "chunk_index": r.chunk_index,
                        "title": r.title,
                        "source_path": r.source_path,
                        "score": round(float(r.similarity), 4),
                        "excerpt": r.content,
                    }
                )
        else:
            q_np = np.asarray(q_vec, dtype=float)
            rows = (
                db.query(RagChunk, RagDocument)
                .join(RagDocument, RagChunk.document_id == RagDocument.id)
                .filter(RagDocument.is_sanitized_demo.is_(True))
                .all()
            )
            scored = []
            for chunk, doc in rows:
                c_np = np.asarray(chunk.embedding, dtype=float)
                sim = float(np.dot(q_np, c_np))
                scored.append(
                    {
                        "chunk_id": chunk.id,
                        "chunk_index": chunk.chunk_index,
                        "title": doc.title,
                        "source_path": doc.source_path,
                        "score": round(sim, 4),
                        "excerpt": chunk.content,
                    }
                )
            scored.sort(key=lambda x: x["score"], reverse=True)
            results = scored[:k]

        return [r for r in results if r["score"] >= self.settings.RAG_SIMILARITY_THRESHOLD]

    def answer_question(self, question: str, db: Session, top_k: int | None = None) -> dict[str, Any]:
        sources = self.retrieve(question, db, top_k=top_k)
        if not sources:
            return {
                "question": question,
                "answer": (
                    "Aucune source fiable dans la documentation Demo ne correspond suffisamment à cette question. "
                    "Je préfère ne pas extrapoler en dehors des documents autorisés."
                ),
                "sources": [],
                "found": False,
                "llm_mode": "local_demo",
            }

        context_blocks = "\n\n".join(
            f"[Source: {s['title']} | {s['source_path']}#chunk-{s['chunk_index']} | score={s['score']:.2f}]\n{s['excerpt']}"
            for s in sources
        )
        factual_summary = (
            f"D'après la documentation autorisée ({sources[0]['title']}) :\n\n"
            + "\n\n".join(f"- **{s['title']}** ({s['source_path']}) : {s['excerpt']}" for s in sources[:2])
        )
        provider = get_llm_provider(self.settings)
        answer, llm_mode = synthesize_grounded_response(
            provider,
            question,
            f"Passages documentaires retrouvés :\n{context_blocks}\n\nSynthèse directe :\n{factual_summary}",
        )
        return {
            "question": question,
            "answer": answer,
            "sources": sources,
            "found": True,
            "llm_mode": llm_mode,
        }
