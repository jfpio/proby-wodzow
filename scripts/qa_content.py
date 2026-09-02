#!/usr/bin/env python3
"""Deterministic QA for the OCR corpus, generated Markdown and built site."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "src" / "content" / "docs"
POLONA_URL = "https://polona.pl/item-view/55e3bbc2-7804-485e-88c7-e9c7ebf672bf?page=0"
EXPECTED_HASH = "bb9575d1648e0128d4865afacdfbc6a9c169684801847d84fb538227eda78a7c"
EXPECTED_SIZE = 44_698_168
EXPECTED = {"pages": 108, "chapters": 29, "widma": 13, "symbols": 39, "trials": 85, "figures": 10}
SOURCE_PDF = ROOT / "Próby wodzów.pdf"
PUBLIC_PDF = ROOT / "public" / "book" / "proby-wodzow.pdf"


errors: list[str] = []


def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Nie można odczytać {path.relative_to(ROOT)}: {exc}")
        return {}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        errors.append(f"Brak poprawnego frontmatter: {path.relative_to(ROOT)}")
        return {}
    raw = text[4:].split("\n---\n", 1)[0]
    result: dict[str, object] = {}
    for line in raw.splitlines():
        match = re.match(r"^([A-Za-z][A-Za-z0-9]*):(?:\s*(.*))?$", line)
        if not match:
            continue
        key, value = match.groups()
        value = (value or "").strip()
        if not value:
            continue
        try:
            result[key] = json.loads(value)
        except json.JSONDecodeError:
            if value.isdigit():
                result[key] = int(value)
            else:
                result[key] = value
    return result


def verify_pdf_and_ocr() -> None:
    # The workspace keeps an additional source copy for OCR reruns, while the
    # repository intentionally contains only the identical public copy used by
    # the site. CI must verify the published PDF without requiring duplication.
    require(PUBLIC_PDF.exists(), f"Brak PDF-u: {PUBLIC_PDF.relative_to(ROOT)}")
    pdfs = [PUBLIC_PDF]
    if SOURCE_PDF.exists():
        pdfs.insert(0, SOURCE_PDF)
    for path in pdfs:
        require(path.stat().st_size == EXPECTED_SIZE, f"Niepoprawny rozmiar {path.name}")
        require(sha256(path) == EXPECTED_HASH, f"Niepoprawna suma SHA-256 {path.name}")

    manifest = load_json(ROOT / "data" / "ocr" / "manifest.json")
    source = manifest.get("source", {})
    ocr = manifest.get("ocr", {})
    upload = manifest.get("upload", {})
    require(source.get("pdfPages") == EXPECTED["pages"], "Manifest: błędna liczba stron PDF")
    require(source.get("pdfBytes") == EXPECTED_SIZE, "Manifest: błędny rozmiar PDF")
    require(source.get("pdfSha256") == EXPECTED_HASH, "Manifest: błędna suma PDF")
    require(source.get("polonaUrl") == POLONA_URL, "Manifest: błędny URL Polony")
    require("Domena publiczna" in str(source.get("rightsStatement", "")), "Manifest: brak oznaczenia domeny publicznej")
    require(ocr.get("actualModels") == ["mistral-ocr-4-1"], "Manifest: przebieg nie jest przypięty do OCR 4.1")
    require(ocr.get("tableFormat") == "html", "Manifest: tableFormat nie jest html")
    require(upload.get("deleted") is True, "Upload Mistral nie został oznaczony jako usunięty")
    require(manifest.get("pageCoverage") == list(range(EXPECTED["pages"])), "Manifest: niepełne pokrycie stron")

    indexes: list[int] = []
    chunks = sorted((ROOT / "data" / "ocr" / "chunks").glob("pages-*.json.gz"))
    require(len(chunks) == 6, "OCR powinien zawierać 6 checkpointów")
    for path in chunks:
        try:
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                response = json.load(stream)
            indexes.extend(int(page["index"]) for page in response.get("pages", []))
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            errors.append(f"Uszkodzony checkpoint {path.name}: {exc}")
    require(sorted(indexes) == list(range(EXPECTED["pages"])), "OCR: luka lub duplikat w 108 stronach")
    require(len(indexes) == len(set(indexes)), "OCR: zduplikowane strony")


def verify_indexes_and_assets() -> None:
    trials = load_json(ROOT / "data" / "trials.json")
    symbols = load_json(ROOT / "data" / "symbols.json")
    widma = load_json(ROOT / "data" / "widma.json")
    figures = load_json(ROOT / "data" / "figures.json")
    structure = load_json(ROOT / "data" / "ocr" / "reports" / "structure.json")

    require(trials.get("count") == EXPECTED["trials"], "Indeks: liczba prób różna od 85")
    require(trials.get("schemaVersion") == 2, "Indeks prób: nieoczekiwana wersja schematu")
    require(bool(trials.get("matchingGuide", {}).get("steps")), "Indeks prób: brak instrukcji dopasowania dla LLM")
    facets = trials.get("facets", [])
    facet_keys = [row.get("key") for row in facets]
    require(len(facets) == 11, "Indeks prób: oczekiwano 11 kategorii redakcyjnych")
    require(len(set(facet_keys)) == len(facet_keys), "Indeks prób: zduplikowane kategorie")
    require(symbols.get("count") == EXPECTED["symbols"], "Indeks: liczba znaków różna od 39")
    require(widma.get("count") == EXPECTED["widma"], "Indeks: liczba widm różna od 13")
    require(figures.get("count") == EXPECTED["figures"], "Indeks: liczba rycin różna od 10")
    require(len(structure.get("chapters", [])) == EXPECTED["chapters"], "Struktura: liczba rozdziałów różna od 29")
    require(structure.get("unresolvedHeadings") == [], "Struktura: nierozstrzygnięte nagłówki")

    trial_rows = trials.get("trials", [])
    require([row.get("number") for row in trial_rows] == list(range(1, 86)), "Próby: luka lub duplikat numeracji")
    require(len({row.get("title") for row in trial_rows}) == 85, "Próby: zduplikowany tytuł")
    for row in trial_rows:
        route = row.get("route", "")
        path = DOCS / f"{route}.md"
        require(path.exists(), f"Próba {row.get('number')}: brak pliku {route}")
        require(bool(row.get("text")), f"Próba {row.get('number')}: brak pełnej treści w indeksie")
        require(str(row.get("path", "")).startswith("/proby-wodzow/"), f"Próba {row.get('number')}: błędna ścieżka")
        require(str(row.get("url", "")).startswith("https://jfpio.github.io/proby-wodzow/"), f"Próba {row.get('number')}: błędny URL")
        pdf_pages = row.get("pdfPages") or [None]
        require(str(row.get("pdfUrl", "")).endswith(f"#page={pdf_pages[0]}"), f"Próba {row.get('number')}: błędny link PDF")
        categories = row.get("traitCategories")
        require(isinstance(categories, list), f"Próba {row.get('number')}: brak kategorii redakcyjnych")
        require(set(categories or []).issubset(set(facet_keys)), f"Próba {row.get('number')}: nieznana kategoria")
        if row.get("traits"):
            require(bool(categories), f"Próba {row.get('number')}: źródłowe cechy nie mają kategorii redakcyjnej")

    expected_counts = {
        key: sum(key in row.get("traitCategories", []) for row in trial_rows)
        for key in facet_keys
    }
    require(
        all(row.get("count") == expected_counts.get(row.get("key")) for row in facets),
        "Indeks prób: błędne liczniki kategorii",
    )

    symbol_rows = symbols.get("symbols", [])
    symbol_ids = [row.get("id") for row in symbol_rows]
    require(len(symbol_ids) == len(set(symbol_ids)) == 39, "Znaki: identyfikatory nie są unikalne")
    for row in symbol_rows:
        require(row.get("verified") is True, f"Znak {row.get('id')}: brak weryfikacji")
        require(isinstance(row.get("aliases"), list), f"Znak {row.get('id')}: brak tablicy aliasów")
        require(bool(row.get("sourceCaption")), f"Znak {row.get('id')}: brak podpisu źródłowego")
        require(len(row.get("bbox", [])) == 4, f"Znak {row.get('id')}: brak współrzędnych")
        asset = ROOT / "public" / str(row.get("asset", "")).removeprefix("/proby-wodzow/")
        require(asset.exists(), f"Znak {row.get('id')}: brak wycinka")

    widmo_rows = widma.get("examples", [])
    require([row.get("number") for row in widmo_rows] == list(range(1, 14)), "Widma: luka w numeracji")
    valid_symbol_ids = set(symbol_ids)
    for row in widmo_rows:
        require(row.get("printedPage") is not None and row.get("pdfPage") is not None, f"Widmo {row.get('number')}: brak stron")
        for occurrence in row.get("symbols", []):
            require(occurrence.get("decision") == "verified", f"Widmo {row.get('number')}: niezweryfikowany znak")
            require(occurrence.get("mappingBasis") == "source-caption-and-manual-glyph-check", f"Widmo {row.get('number')}: brak podstawy mapowania")
            require(occurrence.get("symbolId") in valid_symbol_ids, f"Widmo {row.get('number')}: nieznany symbol")
            asset = ROOT / "public" / str(occurrence.get("asset", "")).removeprefix("/proby-wodzow/")
            require(asset.exists(), f"Widmo {row.get('number')}: brak wycinka znaku")

    for row in figures.get("figures", []):
        require(row.get("verified") is True, f"Rycina {row.get('id')}: brak weryfikacji")
        require(bool(row.get("alt")), f"Rycina {row.get('id')}: brak opisu alternatywnego")
        asset = ROOT / "public" / str(row.get("asset", "")).removeprefix("/proby-wodzow/")
        require(asset.exists(), f"Rycina {row.get('id')}: brak pliku")

    symbol_report = load_json(ROOT / "data" / "ocr" / "reports" / "symbols.json")
    require(symbol_report.get("unresolved") == [], "Raport symboli zawiera nierozstrzygnięte mapowania")
    require(symbol_report.get("occurrences") == sum(len(row.get("symbols", [])) for row in widmo_rows), "Raport symboli: błędna liczba użyć")


def verify_markdown() -> None:
    content_files = sorted((DOCS / "rozdzialy").rglob("*.md"))
    counts = {"chapter": 0, "harc-example": 0, "trial": 0}
    regular_chapter_orders: set[int] = set()
    all_text = ""
    for path in content_files:
        data = frontmatter(path)
        content_type = data.get("contentType")
        require(content_type in counts, f"{path.relative_to(ROOT)}: błędny contentType")
        if content_type in counts:
            counts[str(content_type)] += 1
        required = {"title", "contentType", "order", "printedPages", "pdfPages", "status", "sourceUrl"}
        require(required.issubset(data), f"{path.relative_to(ROOT)}: niepełny frontmatter")
        require(data.get("sourceUrl") == POLONA_URL, f"{path.relative_to(ROOT)}: błędny sourceUrl")
        require(data.get("status") in {"ocr-beta", "verified"}, f"{path.relative_to(ROOT)}: błędny status")
        require(bool(data.get("printedPages")) and bool(data.get("pdfPages")), f"{path.relative_to(ROOT)}: brak zakresu stron")
        text = path.read_text(encoding="utf-8")
        all_text += text + "\n"
        require("/book/proby-wodzow.pdf#page=" in text, f"{path.relative_to(ROOT)}: brak linku do strony PDF")
        require("img-" not in text, f"{path.relative_to(ROOT)}: pozostawiony techniczny obraz OCR")
        if content_type == "chapter" and isinstance(data.get("order"), int) and data.get("order") != 0:
            regular_chapter_orders.add(int(data["order"]))
        if content_type == "trial":
            require(data.get("trialNumber") == data.get("order"), f"{path.relative_to(ROOT)}: niespójny numer próby")
            require(isinstance(data.get("traits"), list), f"{path.relative_to(ROOT)}: brak tablicy cech")
            require(isinstance(data.get("traitCategories"), list), f"{path.relative_to(ROOT)}: brak kategorii redakcyjnych")
        if content_type == "harc-example":
            require(isinstance(data.get("symbolIds"), list) and bool(data.get("symbolIds")), f"{path.relative_to(ROOT)}: brak symbolIds")

    require(regular_chapter_orders == set(range(1, 30)), "Markdown: rozdziały nie mają numerów 1–29")
    require(counts["trial"] == 85, "Markdown: liczba stron prób różna od 85")
    require(counts["harc-example"] == 13, "Markdown: liczba stron widm różna od 13")
    require(counts["chapter"] == 30, "Markdown: oczekiwano 29 rozdziałów i osobnego słownika")
    for figure_id in [f"szkic-{number}" for number in range(1, 10)] + ["laska-wodza"]:
        require(all_text.count(f"/{figure_id}.webp") == 1, f"Rycina {figure_id} nie występuje dokładnie raz")
    require(not re.search(r"(?im)^(?:i?zkic|szkic)[- ]+\d+[-.]?$", all_text), "Pozostawiono techniczny podpis szkicu")
    require(not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]-\n[A-Za-ząćęłńóśźż]", all_text), "Pozostawiono przeniesienie wyrazu między wierszami")

    for path in (ROOT / "public" / "book" / "proby-wodzow.md", ROOT / "public" / "book" / "proby-wodzow.txt", ROOT / "public" / "llms.txt", ROOT / "public" / "llms-full.txt"):
        require(path.exists() and path.stat().st_size > 500, f"Brak lub pusty eksport: {path.relative_to(ROOT)}")


def verify_reports() -> None:
    quality = load_json(ROOT / "data" / "ocr" / "reports" / "quality.json")
    breaks = load_json(ROOT / "data" / "ocr" / "reports" / "line-breaks.json")
    require(quality.get("pages") == 108, "Raport jakości: błędna liczba stron")
    require(quality.get("chapters") == 29, "Raport jakości: błędna liczba rozdziałów")
    require(quality.get("harcExamples") == 13, "Raport jakości: błędna liczba widm")
    require(quality.get("symbols") == 39, "Raport jakości: błędna liczba znaków")
    require(quality.get("trials") == 85, "Raport jakości: błędna liczba prób")
    summary = breaks.get("summary", {})
    require(summary.get("unresolved") == 0, "Raport podziałów: przypadki bez decyzji ręcznej")
    require(summary.get("review") == summary.get("manuallyReviewed"), "Raport podziałów: nie wszystkie przypadki sprawdzono")
    for entry in breaks.get("entries", []):
        required = {"document", "pdfPages", "printedPages", "rule", "confidence", "action", "before", "after", "positions"}
        require(required.issubset(entry), "Raport podziałów: niepełny wpis")
        require(not (entry.get("confidence") == "high" and entry.get("action") == "review"), "Podział wysokiej pewności pozostał bez naprawy")


def verify_built_links() -> None:
    dist = ROOT / "dist"
    if not dist.exists():
        return
    missing: set[str] = set()
    pattern = re.compile(r"(?:href|src)=[\"']([^\"']+)")
    for path in dist.rglob("*.html"):
        for raw in pattern.findall(path.read_text(encoding="utf-8")):
            parsed = urlsplit(raw)
            if parsed.scheme or parsed.netloc or not parsed.path.startswith("/proby-wodzow"):
                continue
            relative = unquote(parsed.path.removeprefix("/proby-wodzow")).lstrip("/")
            candidate = dist / relative
            if not relative:
                candidate = dist / "index.html"
            elif parsed.path.endswith("/"):
                candidate = candidate / "index.html"
            elif not candidate.suffix:
                candidate = candidate / "index.html"
            if not candidate.exists():
                missing.add(parsed.path)
    require(not missing, "Build: niedziałające linki lokalne: " + ", ".join(sorted(missing)[:12]))


def main() -> int:
    verify_pdf_and_ocr()
    verify_indexes_and_assets()
    verify_markdown()
    verify_reports()
    verify_built_links()
    if errors:
        print(f"QA: {len(errors)} błędów")
        for message in errors:
            print(f"- {message}")
        return 1
    print("QA OK: 108 stron, 29 rozdziałów, 13 widm, 39 znaków, 85 prób")
    return 0


if __name__ == "__main__":
    sys.exit(main())
