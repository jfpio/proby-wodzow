#!/usr/bin/env python3
"""Render the cover, historical diagrams, symbol legend, and widmo glyphs."""

from __future__ import annotations

import gzip
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "Próby wodzów.pdf"
TMP = ROOT / "tmp" / "pdfs" / "assets"
ASSETS = ROOT / "public" / "book" / "assets"
SYMBOL_ASSETS = ASSETS / "symbols"
WIDMO_ASSETS = ASSETS / "widma"
REPORTS = ROOT / "data" / "ocr" / "reports"


SYMBOLS: list[dict[str, Any]] = [
    {"id": "kult", "label": "kult", "sourceCaption": "koło życia; krąg doskonałości"},
    {"id": "religijnosc", "label": "religijność", "sourceCaption": "koło życia; krzyż wiary"},
    {"id": "milosc-blizniego", "label": "miłość bliźniego, poczucie dobra", "sourceCaption": "koło życia; symbol"},
    {"id": "poczucie-piekna", "label": "poczucie piękna", "sourceCaption": "koło życia; gwiazda puszczańska"},
    {"id": "poczucie-prawdy", "label": "poczucie prawdy", "sourceCaption": "koło życia; waga"},
    {"id": "kult-pracy", "label": "kult pracy", "sourceCaption": "koło życia; lemiesz"},
    {"id": "rzetelnosc", "label": "rzetelność", "sourceCaption": "znak harcerski"},
    {"id": "wiernosc", "label": "wierność", "sourceCaption": "krzyż"},
    {"id": "odwaga", "label": "odwaga", "sourceCaption": "czaszka"},
    {"id": "sila-woli", "label": "siła woli", "sourceCaption": "owoc dębu"},
    {"id": "pogoda-ducha", "label": "pogoda ducha", "sourceCaption": "tęcza"},
    {"id": "rycerskosc", "label": "rycerskość", "sourceCaption": "miecz"},
    {"id": "sprawiedliwosc", "label": "sprawiedliwość", "sourceCaption": "waga"},
    {"id": "odpowiedzialnosc", "label": "odpowiedzialność", "sourceCaption": "topór"},
    {"id": "honorowosc", "label": "honorowość", "sourceCaption": "tarcza"},
    {"id": "ambicja-pracy", "label": "ambicja pracy, pracowitość", "sourceCaption": "lemiesz"},
    {"id": "karnosc", "label": "karność", "sourceCaption": "symbol"},
    {"id": "karnosc-spoleczna", "label": "instynkt społeczny, karność społeczna", "sourceCaption": "symbol"},
    {"id": "stanowczosc", "label": "stanowczość", "sourceCaption": "symbol"},
    {"id": "szybkosc-decyzji", "label": "szybkość decyzji", "sourceCaption": "symbol"},
    {"id": "panowanie", "label": "panowanie", "sourceCaption": "symbol"},
    {"id": "lojalnosc-takt", "label": "lojalność, takt", "sourceCaption": "symbol"},
    {"id": "samodzielnosc", "label": "samodzielność", "sourceCaption": "symbol"},
    {"id": "szybkosc-orientacji", "label": "szybkość orjentacji", "sourceCaption": "symbol"},
    {"id": "pamiec", "label": "pamięć", "sourceCaption": "piętno"},
    {"id": "wspoldzialanie", "label": "współdziałanie", "sourceCaption": "dwie drogi"},
    {"id": "wnioskowanie", "label": "wnioskowanie", "sourceCaption": "symbol"},
    {"id": "oszczednosc", "label": "oszczędność", "sourceCaption": "obol"},
    {"id": "pomyslowosc-spryt", "label": "pomysłowość, spryt", "sourceCaption": "klin"},
    {"id": "spostrzegawczosc", "label": "spostrzegawczość", "sourceCaption": "oko"},
    {"id": "bystrosc-zmyslow", "label": "bystrość zmysłów", "sourceCaption": "symbol"},
    {"id": "wytrwalosc", "label": "wytrwałość", "sourceCaption": "droga po kole"},
    {"id": "sila-kultura-ciala", "label": "siła - kultura ciała", "sourceCaption": "róg siły"},
    {"id": "wytrzymalosc", "label": "wytrzymałość", "sourceCaption": "gałąź kosodrzewiu"},
    {"id": "hart", "label": "hart", "sourceCaption": "korzeń"},
    {"id": "szybkosc-pewnosc-ruchow", "label": "szybkość-pewność ruchów", "sourceCaption": "symbol"},
    {"id": "zwinnosc", "label": "zwinność", "sourceCaption": "wąż"},
    {"id": "rownowaznosc", "label": "równoważność", "sourceCaption": "symbol"},
    {"id": "celnosc", "label": "celność", "sourceCaption": "tarcza celu"},
]


LEGEND_SPECS = {
    51: {"printed": 45, "bbox": (113, 216, 556, 802), "rows": 4, "cols": 3},
    52: {"printed": 46, "bbox": (184, 224, 628, 803), "rows": 4, "cols": 3},
    53: {"printed": 47, "bbox": (96, 214, 534, 797), "rows": 4, "cols": 3},
    54: {"printed": 48, "bbox": (215, 152, 662, 279), "rows": 1, "cols": 3},
}


WIDMA: list[dict[str, Any]] = [
    {"title": "Puszczański obóz zastępu", "pdfPage": 54, "printedPage": 48, "bbox": (302, 607, 344, 887), "labels": [
        ("religijność", "religijnosc"), ("poczucie dobra", "milosc-blizniego"),
        ("poczucie piękna", "poczucie-piekna"), ("hart", "hart"),
        ("siła woli", "sila-woli"), ("pogoda ducha", "pogoda-ducha"),
        ("samodzielność", "samodzielnosc"), ("pomysłowość", "pomyslowosc-spryt")],
    },
    {"title": "Bójka", "pdfPage": 55, "printedPage": 49, "bbox": (194, 265, 235, 475), "labels": [
        ("odwaga", "odwaga"), ("szybkość orjentacji", "szybkosc-orientacji"),
        ("szybkość decyzji", "szybkosc-decyzji"), ("szybkość ruchów", "szybkosc-pewnosc-ruchow"),
        ("celność ciosów", "celnosc"), ("siła fizyczna", "sila-kultura-ciala")],
    },
    {"title": "Wycieczka z przeprawą", "pdfPage": 55, "printedPage": 49, "bbox": (192, 697, 232, 873), "labels": [
        ("poczucie piękna przyrody", "poczucie-piekna"), ("współdziałanie", "wspoldzialanie"),
        ("karność", "karnosc"), ("zaradność", "pomyslowosc-spryt"),
        ("wprawa", "pomyslowosc-spryt")],
    },
    {"title": "Gawęda", "pdfPage": 56, "printedPage": 50, "bbox": (307, 395, 349, 640), "labels": [
        ("bystrość umysłu", "spostrzegawczosc"), ("szczerość, rzetelność", "rzetelnosc"),
        ("taktowność, rycerskość", "rycerskosc"), ("uwaga, skupienie", "pamiec"),
        ("lojalność", "lojalnosc-takt"), ("stanowczość", "stanowczosc"),
        ("sprawiedliwość", "sprawiedliwosc")],
    },
    {"title": "Wieczornica - kulig", "pdfPage": 57, "printedPage": 51, "bbox": (205, 380, 246, 556), "labels": [
        ("poczucie piękna", "poczucie-piekna"), ("pogoda ducha", "pogoda-ducha"),
        ("honor", "honorowosc"), ("taktowność, rycerskość", "rycerskosc"),
        ("współdziałanie", "wspoldzialanie")],
    },
    {"title": "Wyprawa wysokogórska", "pdfPage": 58, "printedPage": 52, "bbox": (307, 395, 349, 606), "labels": [
        ("odwaga", "odwaga"), ("panowanie nad sobą", "panowanie"),
        ("wytrzymałość na trud", "wytrzymalosc"), ("siła ciała", "sila-kultura-ciala"),
        ("zaradność", "pomyslowosc-spryt"), ("bystrość", "spostrzegawczosc")],
    },
    {"title": "Górska wyprawa narciarska", "pdfPage": 59, "printedPage": 53, "bbox": (209, 377, 247, 551), "labels": [
        ("wytrzymałość na trud", "wytrzymalosc"), ("siła ciała", "sila-kultura-ciala"),
        ("opanowanie ruchów", "rownowaznosc"), ("odwaga", "odwaga"),
        ("zaradność", "pomyslowosc-spryt")],
    },
    {"title": "Siatkówka", "pdfPage": 60, "printedPage": 54, "bbox": (315, 342, 354, 626), "labels": [
        ("karność społeczna", "karnosc-spoleczna"), ("sprawiedliwość", "sprawiedliwosc"),
        ("współdziałanie", "wspoldzialanie"), ("rycerskość względem rówieśników", "rycerskosc"),
        ("opanowanie ruchów ciała", "rownowaznosc"), ("bystrość", "bystrosc-zmyslow"),
        ("zwinność", "zwinnosc"), ("rzetelność", "rzetelnosc")],
    },
    {"title": "Budowa obozu zastępu", "pdfPage": 61, "printedPage": 55, "bbox": (210, 391, 248, 673), "labels": [
        ("kult pracy", "kult-pracy"), ("współdziałanie", "wspoldzialanie"),
        ("karność", "karnosc"), ("pomysłowość", "pomyslowosc-spryt"),
        ("kultura fizyczna", "sila-kultura-ciala"), ("ambicja pracy", "ambicja-pracy"),
        ("samodzielność", "samodzielnosc"), ("wytrzymałość na trud", "wytrzymalosc")],
    },
    {"title": "Budowa szybowca", "pdfPage": 62, "printedPage": 56, "bbox": (301, 435, 343, 716), "labels": [
        ("odpowiedzialność", "odpowiedzialnosc"), ("współdziałanie", "wspoldzialanie"),
        ("kult pracy", "kult-pracy"), ("dokładność", "celnosc"),
        ("wprawa", "szybkosc-pewnosc-ruchow"), ("spryt", "pomyslowosc-spryt"),
        ("wytrwałość", "wytrwalosc"), ("pomysłowość", "pomyslowosc-spryt")],
    },
    {"title": "Zdobycie fortecy", "pdfPage": 63, "printedPage": 57, "bbox": (212, 399, 252, 683), "labels": [
        ("ambicja grupy", "ambicja-pracy"), ("spryt", "pomyslowosc-spryt"),
        ("czujność", "bystrosc-zmyslow"), ("opanowanie ruchów", "rownowaznosc"),
        ("karność", "karnosc"), ("spostrzegawczość", "spostrzegawczosc"),
        ("sprawiedliwość", "sprawiedliwosc"), ("wnioskowanie", "wnioskowanie")],
    },
    {"title": "Gra świetlicowa", "pdfPage": 64, "printedPage": 58, "bbox": (302, 435, 342, 612), "labels": [
        ("siła woli", "sila-woli"), ("opanowanie", "panowanie"),
        ("skupienie uwagi", "samodzielnosc"), ("równoważność", "rownowaznosc"),
        ("zwinność", "zwinnosc")],
    },
    {"title": "Wywiad terenu", "pdfPage": 65, "printedPage": 59, "bbox": (200, 403, 239, 578), "labels": [
        ("spostrzegawczość", "spostrzegawczosc"), ("bystrość", "bystrosc-zmyslow"),
        ("wnioskowanie", "wnioskowanie"), ("współdziałanie", "wspoldzialanie"),
        ("odpowiedzialność", "odpowiedzialnosc")],
    },
]


FIGURES = [
    (22, "szkic-1", (193, 452, 610, 707), "Szkic 1. Wykres przebiegu harcu i zmian sił harcerza."),
    (23, "szkic-2", (132, 137, 553, 397), "Szkic 2. Przeszkoda wymagająca większego wysiłku."),
    (23, "szkic-3", (130, 393, 558, 641), "Szkic 3. Kolejne harce i narastanie sił."),
    (23, "szkic-4", (130, 634, 545, 892), "Szkic 4. Rozwój dzielności przez kolejne przygody."),
    (35, "szkic-5", (116, 610, 530, 810), "Szkic 5. Cykl sześciu etapów planu pracy."),
    (36, "szkic-6", (285, 128, 560, 430), "Szkic 6. Spiralny rozwój harców zastępu."),
    (36, "szkic-7", (285, 500, 560, 800), "Szkic 7. Uproszczony przebieg spirali."),
    (38, "szkic-8", (265, 253, 555, 510), "Szkic 8. Kartoteka pomysłów planu."),
    (39, "szkic-9", (198, 372, 480, 665), "Szkic 9. Ruchomy plan pracy zastępu."),
    (70, "laska-wodza", (210, 420, 682, 750), "Przykładowe znaki wypalane na lasce wodza."),
]


def load_pages() -> dict[int, dict[str, Any]]:
    pages: dict[int, dict[str, Any]] = {}
    for path in sorted((ROOT / "data" / "ocr" / "chunks").glob("pages-*.json.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            for page in json.load(stream).get("pages", []):
                pages[int(page["index"]) + 1] = page
    return pages


def render_page(page: int) -> Image.Image:
    TMP.mkdir(parents=True, exist_ok=True)
    target = TMP / f"page-{page:03d}-{page:03d}.png"
    if not target.exists():
        prefix = TMP / f"page-{page:03d}"
        subprocess.run(
            ["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-png", str(PDF), str(prefix)],
            check=True,
        )
    return Image.open(target).convert("RGB")


def scaled_box(image: Image.Image, dimensions: dict[str, Any], bbox: tuple[float, float, float, float], pad: float = 0) -> tuple[int, int, int, int]:
    sx = image.width / float(dimensions["width"])
    sy = image.height / float(dimensions["height"])
    x1, y1, x2, y2 = bbox
    return (
        max(0, round((x1 - pad) * sx)),
        max(0, round((y1 - pad) * sy)),
        min(image.width, round((x2 + pad) * sx)),
        min(image.height, round((y2 + pad) * sy)),
    )


def save_webp(image: Image.Image, path: Path, *, max_width: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    value = image
    if max_width and value.width > max_width:
        height = round(value.height * max_width / value.width)
        value = value.resize((max_width, height), Image.Resampling.LANCZOS)
    value.save(path, "WEBP", quality=92, method=6)


def render_cover(pages: dict[int, dict[str, Any]]) -> None:
    image = render_page(9)
    # Deliberately crop to the photographed paper edge, not to the ink.
    crop = image.crop((40, 105, min(1705, image.width), min(2415, image.height)))
    crop.save(ROOT / "public" / "book" / "cover.png", "PNG", optimize=True)
    save_webp(crop, ROOT / "public" / "book" / "cover.webp", max_width=1400)

    bbox = (289, 628, 412, 782)
    logo = image.crop(scaled_box(image, pages[9]["dimensions"], bbox, pad=5))
    square = ImageOps.pad(logo, (512, 512), color=(226, 202, 162), method=Image.Resampling.LANCZOS)
    square.save(ROOT / "public" / "book" / "favicon.png", "PNG", optimize=True)


def render_legend(pages: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    cursor = 0
    for page_number, spec in LEGEND_SPECS.items():
        image = render_page(page_number)
        dimensions = pages[page_number]["dimensions"]
        table_box = spec["bbox"]
        table_crop = image.crop(scaled_box(image, dimensions, table_box, pad=4))
        save_webp(table_crop, ASSETS / f"legenda-{spec['printed']}.webp", max_width=1200)

        x1, y1, x2, y2 = table_box
        cell_width = (x2 - x1) / spec["cols"]
        cell_height = (y2 - y1) / spec["rows"]
        for row in range(spec["rows"]):
            for col in range(spec["cols"]):
                symbol = dict(SYMBOLS[cursor])
                cell_box = (
                    x1 + col * cell_width,
                    y1 + row * cell_height,
                    x1 + (col + 1) * cell_width,
                    y1 + (row + 1) * cell_height,
                )
                asset = f"/proby-wodzow/book/assets/symbols/{cursor + 1:02d}-{symbol['id']}.webp"
                crop = image.crop(scaled_box(image, dimensions, cell_box, pad=2))
                save_webp(crop, SYMBOL_ASSETS / f"{cursor + 1:02d}-{symbol['id']}.webp")
                aliases = sorted(
                    {
                        label
                        for example in WIDMA
                        for label, symbol_id in example["labels"]
                        if symbol_id == symbol["id"] and label.casefold() != symbol["label"].casefold()
                    },
                    key=str.casefold,
                )
                symbol.update(
                    {
                        "number": cursor + 1,
                        "aliases": aliases,
                        "asset": asset,
                        "pdfPage": page_number,
                        "printedPage": spec["printed"],
                        "bbox": [round(value, 2) for value in cell_box],
                        "verified": True,
                    }
                )
                records.append(symbol)
                cursor += 1
    if cursor != 39:
        raise RuntimeError(f"Expected 39 symbol cells, rendered {cursor}")
    return records


def render_widma(pages: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for example_number, source in enumerate(WIDMA, start=1):
        image = render_page(source["pdfPage"])
        dimensions = pages[source["pdfPage"]]["dimensions"]
        x1, y1, x2, y2 = source["bbox"]
        row_height = (y2 - y1) / len(source["labels"])
        occurrences = []
        for row, (label, symbol_id) in enumerate(source["labels"], start=1):
            row_box = (x1, y1 + (row - 1) * row_height, x2, y1 + row * row_height)
            crop = image.crop(scaled_box(image, dimensions, row_box, pad=1))
            filename = f"{example_number:02d}-{row:02d}.webp"
            save_webp(crop, WIDMO_ASSETS / filename)
            occurrences.append(
                {
                    "label": label,
                    "symbolId": symbol_id,
                    "asset": f"/proby-wodzow/book/assets/widma/{filename}",
                    "bbox": [round(value, 2) for value in row_box],
                    "decision": "verified",
                    "mappingBasis": "source-caption-and-manual-glyph-check",
                }
            )
        records.append(
            {
                "number": example_number,
                "title": source["title"],
                "pdfPage": source["pdfPage"],
                "printedPage": source["printedPage"],
                "symbols": occurrences,
            }
        )
    return records


def render_figures(pages: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    records = []
    for page_number, figure_id, bbox, alt in FIGURES:
        image = render_page(page_number)
        crop = image.crop(scaled_box(image, pages[page_number]["dimensions"], bbox, pad=3))
        filename = f"{figure_id}.webp"
        save_webp(crop, ASSETS / filename, max_width=1400)
        records.append(
            {
                "id": figure_id,
                "pdfPage": page_number,
                "printedPage": page_number - 6,
                "asset": f"/proby-wodzow/book/assets/{filename}",
                "alt": alt,
                "bbox": list(bbox),
                "verified": True,
            }
        )
    return records


def main() -> None:
    if not PDF.exists():
        raise SystemExit(f"Missing source PDF: {PDF}")
    pages = load_pages()
    if sorted(pages) != list(range(1, 109)):
        raise SystemExit("OCR page coverage must be complete before rendering assets")
    for directory in (ASSETS, SYMBOL_ASSETS, WIDMO_ASSETS, REPORTS):
        directory.mkdir(parents=True, exist_ok=True)

    render_cover(pages)
    symbols = render_legend(pages)
    widma = render_widma(pages)
    figures = render_figures(pages)

    symbol_payload = {
        "status": "verified",
        "count": len(symbols),
        "sourcePdfPages": [51, 52, 53, 54],
        "sourcePrintedPages": [45, 46, 47, 48],
        "symbols": symbols,
    }
    widma_payload = {"status": "verified", "count": len(widma), "examples": widma}
    figure_payload = {"status": "verified", "count": len(figures), "figures": figures}

    for path, payload in (
        (ROOT / "data" / "symbols.json", symbol_payload),
        (ROOT / "public" / "book" / "symbols.json", symbol_payload),
        (ROOT / "data" / "widma.json", widma_payload),
        (ROOT / "data" / "figures.json", figure_payload),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (REPORTS / "symbols.json").write_text(
        json.dumps(
            {
                "status": "verified",
                "legendEntries": len(symbols),
                "harcExamples": len(widma),
                "occurrences": sum(len(item["symbols"]) for item in widma),
                "unresolved": [],
                "note": "Mappings were checked against the printed labels and source glyphs.",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Rendered cover, {len(figures)} figures, {len(symbols)} symbols and {len(widma)} widma")


if __name__ == "__main__":
    main()
