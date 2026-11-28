import io
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib


def _extract_xml_from_zip(raw_bytes: bytes, entry_pattern: str, tag_suffix: str) -> str:
    """Extract text from .docx or .pptx using Python's built-in zipfile + ElementTree."""
    chunks = []
    regex = re.compile(entry_pattern, re.IGNORECASE)

    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        matched_names = [name for name in zf.namelist() if regex.match(name)]
        matched_names.sort(key=lambda n: int((re.findall(r"\d+", n) or ["0"])[0]))

        for name in matched_names:
            xml_bytes = zf.read(name)
            root = ET.fromstring(xml_bytes)
            texts = [
                elem.text.strip()
                for elem in root.iter()
                if elem.tag.endswith(tag_suffix) and elem.text and elem.text.strip()
            ]
            if texts:
                chunks.append(" ".join(texts))

    return "\n".join(chunks).strip()


def _extract_pdf_text(raw_bytes: bytes) -> str:
    """Extract PDF text using pypdf if installed, with a pure-stdlib zlib fallback."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        joined = "\n".join(p for p in pages if p).strip()
        if joined:
            return joined
    except Exception:
        pass

                                                      
    latin = raw_bytes.decode("latin1", errors="ignore")
    pieces = []

    def parse_ops(text: str) -> None:
        for block in re.findall(r"BT[\s\S]*?ET", text):
            for m in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", block):
                pieces.append(re.sub(r"\\([()\\])", r"\1", m.group(1)))
            for arr in re.finditer(r"\[([\s\S]*?)\]\s*TJ", block):
                parts = [
                    re.sub(r"\\([()\\])", r"\1", s.group(1))
                    for s in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr.group(1))
                ]
                if parts:
                    pieces.append("".join(parts))

    parse_ops(latin)

    for m in re.finditer(rb"stream\r?\n([\s\S]*?)\r?\n?endstream", raw_bytes):
        stream_data = m.group(1)
        if 6 <= len(stream_data) <= 4 * 1024 * 1024:
            try:
                decompressed = zlib.decompress(stream_data).decode("latin1", errors="ignore")
                parse_ops(decompressed)
            except Exception:
                continue

    return re.sub(r"\s+", " ", " ".join(pieces)).strip()


def extract_text_from_file(filename: str, raw_bytes: bytes) -> str:
    name = (filename or "").lower()

    if name.endswith(".doc") or name.endswith(".ppt"):
        raise ValueError(
            "Legacy binary .doc/.ppt files are not supported. Save as .docx or .pptx, or paste text."
        )

    if name.endswith((".txt", ".md", ".csv", ".json")):
        return raw_bytes.decode("utf-8", errors="ignore").strip()

    if name.endswith(".docx"):
        return _extract_xml_from_zip(raw_bytes, r"^word/document\.xml$", "}t")

    if name.endswith(".pptx"):
        return _extract_xml_from_zip(raw_bytes, r"^ppt/slides/slide\d+\.xml$", "}t")

    if name.endswith(".pdf"):
        return _extract_pdf_text(raw_bytes)

    return raw_bytes.decode("utf-8", errors="ignore").strip()
