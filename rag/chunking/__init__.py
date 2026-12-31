"""Heading-aware Markdown chunker preserving section titles and full metadata."""

from dataclasses import dataclass
import hashlib
import re
from typing import Dict, List

from rag.loaders import LoadedDocument


@dataclass
class DocumentChunk:
    chunk_id: str
    text: str
    metadata: Dict[str, object]


_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")


def _split_large_text(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Split a section that exceeds chunk_size while respecting paragraph/line boundaries."""
    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    chunks: List[str] = []
    start = 0
    step = max(chunk_size - chunk_overlap, 100)
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            break_at = text.rfind("\n\n", start, end)
            if break_at <= start + int(chunk_size * 0.4):
                break_at = text.rfind("\n", start, end)
            if break_at <= start + int(chunk_size * 0.4):
                break_at = text.rfind(" ", start, end)
            if break_at > start:
                end = break_at
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - chunk_overlap, start + step if end == start else end - chunk_overlap)
    return chunks


def chunk_document(
    loaded: LoadedDocument,
    chunk_size: int = 1200,
    chunk_overlap: int = 180,
) -> List[DocumentChunk]:
    """Split a LoadedDocument into semantic heading-aware chunks with full metadata."""
    lines = loaded.content.splitlines()
    sections: List[tuple[str, List[str]]] = []
    heading_stack: Dict[int, str] = {}
    current_heading = loaded.manifest.title
    buffer: List[str] = []

    for line in lines:
        match = _HEADING_RE.match(line)
        if match:
            if buffer:
                body = "\n".join(buffer).strip()
                if body:
                    sections.append((current_heading, [body]))
                buffer = []
            level = len(match.group(1))
            heading_text = match.group(2).strip()
            heading_stack[level] = heading_text
            for k in list(heading_stack.keys()):
                if k > level:
                    del heading_stack[k]
            current_heading = " > ".join(heading_stack[k] for k in sorted(heading_stack.keys()))
        else:
            buffer.append(line)

    if buffer:
        body = "\n".join(buffer).strip()
        if body:
            sections.append((current_heading, [body]))

    chunks: List[DocumentChunk] = []
    chunk_index = 0
    for section_heading, parts in sections:
        full_section = "\n\n".join(parts)
        for piece in _split_large_text(full_section, chunk_size, chunk_overlap):
            chunk_text = f"[{loaded.manifest.document_id}] {section_heading}\n\n{piece}"
            raw_id = f"{loaded.manifest.document_id}:{chunk_index}:{loaded.content_hash[:12]}"
            chunk_id = hashlib.md5(raw_id.encode("utf-8")).hexdigest()
            metadata = {
                "document_id": loaded.manifest.document_id,
                "title": loaded.manifest.title,
                "category": loaded.manifest.category,
                "version": loaded.manifest.version,
                "effective_date": loaded.manifest.effective_date,
                "source_type": loaded.manifest.source_type,
                "tags": loaded.manifest.tags,
                "access_level": loaded.manifest.access_level,
                "is_synthetic": loaded.manifest.is_synthetic,
                "section": section_heading,
                "chunk_index": chunk_index,
                "content_hash": loaded.content_hash,
                "file_format": loaded.file_format,
                "source_file": loaded.manifest.filename,
                "page": None,
                "text": chunk_text,
            }
            chunks.append(DocumentChunk(chunk_id=chunk_id, text=chunk_text, metadata=metadata))
            chunk_index += 1

    return chunks
