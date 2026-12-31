"""Document loaders and rag_manifest.json parser with strict path validation."""

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
from typing import List, Optional

from shared.utilities import safe_resolve_path


@dataclass
class ManifestDocument:
    document_id: str
    filename: str
    pdf_filename: Optional[str]
    title: str
    category: str
    version: str
    effective_date: str
    source_type: str
    tags: List[str] = field(default_factory=list)
    access_level: str = "INTERNAL"
    is_synthetic: bool = True


@dataclass
class LoadedDocument:
    manifest: ManifestDocument
    content: str
    content_hash: str
    source_path: Path
    file_format: str  # "markdown" or "pdf"
    page_count: Optional[int] = None


def get_dataset_dir() -> Path:
    return Path(os.getenv("DATASET_DIR", "dataset/CargoMind_Sample_Dataset"))


def load_manifest(dataset_dir: Optional[Path] = None) -> List[ManifestDocument]:
    """Read and parse rag_manifest.json from the dataset directory."""
    base = dataset_dir or get_dataset_dir()
    manifest_path = safe_resolve_path(base, "rag_manifest.json")
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    docs: List[ManifestDocument] = []
    for entry in raw.get("documents", []):
        docs.append(
            ManifestDocument(
                document_id=entry["document_id"],
                filename=entry["filename"],
                pdf_filename=entry.get("pdf_filename"),
                title=entry["title"],
                category=entry["category"],
                version=str(entry.get("version", "1.0")),
                effective_date=str(entry.get("effective_date", "")),
                source_type=entry.get("source_type", "sop"),
                tags=list(entry.get("tags", [])),
                access_level=entry.get("access_level", "INTERNAL"),
                is_synthetic=bool(entry.get("is_synthetic", True)),
            )
        )
    return docs


def load_document_content(
    manifest_doc: ManifestDocument,
    dataset_dir: Optional[Path] = None,
    prefer_markdown: bool = True,
) -> LoadedDocument:
    """Safely load a document's text, preferring Markdown and falling back to PDF."""
    base = dataset_dir or get_dataset_dir()

    if prefer_markdown and manifest_doc.filename:
        md_path = safe_resolve_path(base, manifest_doc.filename)
        if md_path.exists():
            text = md_path.read_text(encoding="utf-8")
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            return LoadedDocument(
                manifest=manifest_doc,
                content=text,
                content_hash=digest,
                source_path=md_path,
                file_format="markdown",
            )

    if manifest_doc.pdf_filename:
        pdf_path = safe_resolve_path(base, manifest_doc.pdf_filename)
        if pdf_path.exists():
            from pypdf import PdfReader

            reader = PdfReader(str(pdf_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n\n".join(pages)
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            return LoadedDocument(
                manifest=manifest_doc,
                content=text,
                content_hash=digest,
                source_path=pdf_path,
                file_format="pdf",
                page_count=len(pages),
            )

    raise FileNotFoundError(
        f"Neither Markdown ({manifest_doc.filename}) nor PDF ({manifest_doc.pdf_filename}) found for {manifest_doc.document_id}."
    )
