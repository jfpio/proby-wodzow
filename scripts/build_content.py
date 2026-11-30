#!/usr/bin/env python3
"""Build the Proby wodzow Markdown corpus and public indexes from Mistral OCR."""

from __future__ import annotations

import gzip
import html
import json
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

try:
    from scripts.line_breaks import Line, clean_lines
except ModuleNotFoundError:
    from line_breaks import Line, clean_lines


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "src" / "content" / "docs"
REPORTS = ROOT / "data" / "ocr" / "reports"
PUBLIC_BOOK = ROOT / "public" / "book"
POLONA_URL = "https://polona.pl/item-view/55e3bbc2-7804-485e-88c7-e9c7ebf672bf?page=0"
BASE = "/proby-wodzow"
PUBLIC_SITE = "https://jfpio.github.io/proby-wodzow"
EDITOR_CREDIT = "Opracowanie wydania cyfrowego: hm. Jan Piotrowski HR"


# The book uses 123 source spellings and compound labels for traits. Keep those
# labels intact, but also expose a deliberately small editorial taxonomy for
# practical browsing. The categories are aids for discovery, not quotations
# from the 1935 edition.
TRIAL_FACETS = [
    {
        "key": "pomyslowosc",
        "label": "Pomysłowość i spryt",
        "description": "Rozwiązywanie problemów, wnioskowanie, inicjatywa i nieszablonowe pomysły.",
        "terms": ["spryt", "pomyslow", "inteligenc", "wnioskowan", "bystro", "dowcip", "inicjatyw", "przedsiebior"],
    },
    {
        "key": "zaradnosc",
        "label": "Zaradność i praktyczność",
        "description": "Samodzielne radzenie sobie oraz praktyczne umiejętności terenowe i codzienne.",
        "terms": ["zarad", "samowystar", "wpraw", "technik", "gotowan", "wezly", "zarobk", "obrona przeciwgaz", "przeprawa"],
    },
    {
        "key": "odwaga",
        "label": "Odwaga i pewność siebie",
        "description": "Podejmowanie wyzwań, działanie mimo obawy i wiara we własne możliwości.",
        "terms": ["odwaga", "zimna krew", "ryzyko", "pewnosc siebie", "wiara we wlasne sily", "gotowosc", "strach", "pogoda ducha"],
    },
    {
        "key": "samodyscyplina",
        "label": "Wytrwałość i samokontrola",
        "description": "Cierpliwość, siła woli, skupienie, opanowanie i konsekwencja.",
        "terms": ["cierpliw", "sila woli", "wytrwal", "opanowanie", "karnosc", "skupienie", "podzielnosc uwagi", "poczucie obowiazku"],
    },
    {
        "key": "sprawnosc",
        "label": "Siła i sprawność fizyczna",
        "description": "Siła, kondycja, szybkość, zwinność oraz odporność na trud i niedostatek.",
        "terms": ["sila", "wytrzym", "wyrobienie fizyczne", "skok w dal", "szybkosc", "zwin"],
    },
    {
        "key": "zrecznosc",
        "label": "Zręczność i celność",
        "description": "Koordynacja ruchowa, równowaga, precyzja i pewność ręki.",
        "terms": ["zrecz", "celnosc", "pewnosc reki", "rownowag", "opanowanie ruchow", "dotyk"],
    },
    {
        "key": "obserwacja",
        "label": "Spostrzegawczość i ocena",
        "description": "Uważność, pamięć, dokładność i ocenianie czasu, odległości lub innych wielkości.",
        "terms": ["spostrzeg", "pamiec", "dokladnosc", "ocena", "powonienia", "podzielnosc uwagi", "skupienie", "zaciekawienie"],
    },
    {
        "key": "teren",
        "label": "Orientacja, tropienie i przyroda",
        "description": "Poruszanie się w terenie, wywiad, tropienie i poznawanie przyrody.",
        "terms": ["tropien", "wywiad", "orjent", "orient", "szukanie polnocy", "ptak", "drzew", "przyrod", "teren"],
    },
    {
        "key": "odpowiedzialnosc",
        "label": "Rzetelność i odpowiedzialność",
        "description": "Obowiązkowość, uczciwość, honor, ofiarność i działanie dla wspólnej sprawy.",
        "terms": ["rzeteln", "odpowiedzial", "obowiaz", "uczciw", "honor", "ofiarn", "dobro sprawy", "obrona"],
    },
    {
        "key": "tworczosc",
        "label": "Twórczość i komunikacja",
        "description": "Muzyka, słowo, obraz, ekspresja, estetyka i przygotowanie obrzędowe.",
        "terms": ["muzykal", "charakteryz", "pismo obrazk", "wyrazania sie", "poczucie piekna", "obrzed", "piosenk", "literat"],
    },
    {
        "key": "planowanie",
        "label": "Planowanie i decyzje",
        "description": "Rozważne planowanie, szybkie decyzje, inicjatywa oraz ocena czasu.",
        "terms": ["planowan", "roztrop", "decyzj", "przedsiebior", "inicjatyw", "orjentacja czasu", "ocena czasu"],
    },
]


@dataclass(frozen=True)
class Block:
    text: str
    pdf_page: int
    block_type: str
    top: int | None
    bottom: int | None
    page_height: int | None


CHAPTERS = [
    (1, "Wstęp", "wstęp", 7),
    (2, "Harcerstwo", "harcerstwo", 9),
    (3, "Marzenie", "marzenie", 10),
    (4, "Ideał-szczęście", "ideał-szczęście", 11),
    (5, "Siła", "siła", 12),
    (6, "Dzielność", "dzielność", 12),
    (7, "Harc", "harc", 13),
    (8, "Plan", "plan", 15),
    (9, "Złudy", "złudy", 18),
    (10, "Warunek", "warunek", 19),
    (11, "Harce ducha", "harce ducha", 22),
    (12, "Światopogląd", "światopogląd", 23),
    (13, "Technika", "technika", 24),
    (14, "Specjalizacja", "specjalizacja", 26),
    (15, "Spirala pracy", "spirala pracy", 27),
    (16, "Pomysły", "pomysły", 31),
    (17, "Projekt", "projekt", 34),
    (18, "Bogu", "bogu", 35),
    (19, "Polsce", "polsce", 36),
    (20, "Bliźnim", "bliźnim", 37),
    (21, "Sobie", "sobie", 38),
    (22, "Puszczaństwo", "puszczaństwo", 40),
    (23, "Widma harców", "widma harców", 44),
    (24, "Kult", "kult", 60),
    (25, "Obrzędy", "obrzędy", 61),
    (26, "Zbiórka", "zbiórka", 65),
    (27, "Elita", "elita", 67),
    (28, "Wódz", "wódz", 68),
    (29, "Próby wodzów", "próby wodzów", 73),
]


# Mistral correctly detects the drawings, but the print layout sometimes puts a
# drawing in the middle of a sentence. Place each facsimile next to the complete
# paragraph instead of reproducing that accidental reading order.
FIGURE_INSERTIONS = {
    (22, "Linją E₁A₂ biegnie"): ("after", ["szkic-1"]),
    (24, "nego poziomu prowadzi"): ("after", ["szkic-2", "szkic-3", "szkic-4"]),
    (35, "inicjatywa oparta"): ("after", ["szkic-5"]),
    (36, "Drogę taką harców"): ("before", ["szkic-6"]),
    (36, "VI (inicjatywa)"): ("after", ["szkic-7"]),
    (38, "Zastępowy przegląda"): ("before", ["szkic-8"]),
    (39, "odpowiedniemi kartkami"): ("after", ["szkic-9"]),
    (70, "Dla przykładu zamieszczam"): ("after", ["laska-wodza"]),
}


OBVIOUS_CORRECTIONS = {
    "nobilityjącym": "nobilitującym",
    "zapalkę": "zapałkę",
    "szalas": "szałas",
    "harecem": "harcem",
    "pokażes czarną": "pokażesz czarną",
    "technicza": "techniczna",
    "ojca, makę": "ojca, matkę",
    "zda.nia": "zdania",
    "kota,,": "kota,",
    "Masz tu oto inę": "Masz tu oto linę",
    "w lkręgu": "w kręgu",
    "spotrzegawczość": "spostrzegawczość",
    "przynieść i powiedz": "przynieś i powiedz",
    " l. t. p.": " i. t. p.",
    "IV (inicjatywa), dochodzimy": "VI (inicjatywa), dochodzimy",
}


MANUAL_BREAK_REVIEWS = {
    ("rozdzialy/13-technika", "Dzielność techniczna"): {
        "decision": "preserve",
        "reason": "Zdanie pozostaje osobnym akapitem po wyróżnionej zapowiedzi „Konkluzja”.",
    },
    ("rozdzialy/20-bliznim", "Państwo, naród"): {
        "decision": "preserve",
        "reason": "Wyliczenie rozpoczyna się po dwukropku na nowej stronie skanu.",
    },
    ("rozdzialy/21-sobie", "Zaczniesz nowe życie:"): {
        "decision": "preserve",
        "reason": "Źródło wyróżnia tę zapowiedź jako osobny akapit.",
    },
    ("rozdzialy/21-sobie", "Zburzysz w sobie"): {
        "decision": "preserve",
        "reason": "To początek osobnego ustępu następującego po zapowiedzi.",
    },
}


def load_pages() -> list[dict[str, Any]]:
    pages: dict[int, dict[str, Any]] = {}
    for path in sorted((ROOT / "data" / "ocr" / "chunks").glob("pages-*.json.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            response = json.load(stream)
        for page in response.get("pages", []):
            index = int(page["index"])
            if index in pages:
                raise RuntimeError(f"Duplicate OCR page index {index}")
            pages[index] = page
    if sorted(pages) != list(range(108)):
        raise RuntimeError("OCR coverage is not exactly page indexes 0-107")
    return [pages[index] for index in range(108)]


def page_blocks(page: dict[str, Any]) -> list[Block]:
    result: list[Block] = []
    dimensions = page.get("dimensions") or {}
    pdf_page = int(page["index"]) + 1
    for raw in page.get("blocks") or []:
        block_type = str(raw.get("type", "text"))
        if block_type in {"header", "footer"}:
            continue
        text = str(raw.get("content", "")).strip()
        if not text:
            continue
        result.append(
            Block(
                text=text,
                pdf_page=pdf_page,
                block_type=block_type,
                top=raw.get("top_left_y"),
                bottom=raw.get("bottom_right_y"),
                page_height=dimensions.get("height"),
            )
        )
    return result


def normalize_heading(text: str) -> str:
    value = re.sub(r"^[#\s]+", "", text)
    value = value.replace("**", "").replace("__", "").strip()
    value = value.rstrip(".:").strip().lower()
    return re.sub(r"\s+", " ", value)


def heading_text(text: str) -> str:
    value = re.sub(r"^[#\s]+", "", text)
    value = value.replace("**", "").replace("__", "").strip()
    return value.rstrip(".").strip()


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.translate(str.maketrans({"ł": "l", "Ł": "L"})))
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")


def fold_for_match(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.translate(str.maketrans({"ł": "l", "Ł": "L"})))
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"\s+", " ", ascii_value).strip()


def trial_facet_keys(traits: list[str]) -> list[str]:
    haystack = fold_for_match(" ".join(traits))
    return [
        str(facet["key"])
        for facet in TRIAL_FACETS
        if any(term in haystack for term in facet["terms"])
    ]


def facet_index(trials: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts = {
        str(facet["key"]): sum(
            str(facet["key"]) in trial["traitCategories"] for trial in trials
        )
        for facet in TRIAL_FACETS
    }
    return [
        {
            "key": facet["key"],
            "label": facet["label"],
            "description": facet["description"],
            "count": counts[str(facet["key"])],
        }
        for facet in TRIAL_FACETS
    ]


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def apply_corrections(text: str) -> str:
    value = text
    for wrong, right in OBVIOUS_CORRECTIONS.items():
        value = value.replace(wrong, right)
    return value


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def figure_markdown(figure: dict[str, Any]) -> str:
    alt = html.escape(str(figure["alt"]), quote=True)
    return (
        '<figure class="book-figure">\n'
        f'  <img src="{figure["asset"]}" alt="{alt}" loading="lazy" />\n'
        f'  <figcaption>{html.escape(str(figure["alt"]))} '
        f'<a href="{BASE}/book/proby-wodzow.pdf#page={figure["pdfPage"]}">'
        f'Skan: s. {figure["printedPage"]}</a>.</figcaption>\n'
        "</figure>"
    )


def replace_block_text(block: Block) -> str | None:
    if block.block_type in {"image", "caption"}:
        return None
    if block.block_type == "table":
        return block.text
    if block.block_type == "title":
        title = heading_text(block.text)
        return f"## {title}"
    return apply_corrections(block.text)


def blocks_to_markdown(
    blocks: Iterable[Block],
    *,
    document: str,
    report: list[dict[str, Any]],
    figures: list[dict[str, Any]],
) -> str:
    by_id = {item["id"]: item for item in figures}
    lines: list[Line] = []
    for block in blocks:
        text = replace_block_text(block)
        if text is None:
            continue
        matching = [
            (placement, ids)
            for (page, marker), (placement, ids) in FIGURE_INSERTIONS.items()
            if page == block.pdf_page and marker in text
        ]
        for placement, ids in matching:
            if placement == "before":
                for figure_id in ids:
                    lines.append(Line(figure_markdown(by_id[figure_id]), block.pdf_page, block_type="image"))
                    lines.append(Line("", block.pdf_page))
        lines.append(
            Line(
                text=text,
                pdf_page=block.pdf_page,
                block_type=block.block_type,
                top=block.top,
                bottom=block.bottom,
                page_height=block.page_height,
            )
        )
        lines.append(Line("", block.pdf_page))
        for placement, ids in matching:
            if placement == "after":
                for figure_id in ids:
                    lines.append(Line(figure_markdown(by_id[figure_id]), block.pdf_page, block_type="image"))
                    lines.append(Line("", block.pdf_page))
    return clean_lines(lines, document=document, report=report)


def source_note(pdf_pages: list[int]) -> str:
    printed = sorted({page - 6 for page in pdf_pages if 13 <= page <= 98})
    pdf_label = str(pdf_pages[0]) if len(pdf_pages) == 1 else f"{pdf_pages[0]}–{pdf_pages[-1]}"
    printed_label = "—"
    if printed:
        printed_label = str(printed[0]) if len(printed) == 1 else f"{printed[0]}–{printed[-1]}"
    return (
        '<p class="source-note">'
        f'Źródło: strony drukowane {printed_label}; '
        f'<a href="{BASE}/book/proby-wodzow.pdf#page={pdf_pages[0]}">strony PDF {pdf_label}</a>. '
        f'<a href="{POLONA_URL}">Rekord w Polonie</a>.'
        "</p>"
    )


def beta_notice() -> str:
    return (
        "> **Status: transkrypcja OCR — wersja beta.** Zachowano pisownię wydania z 1935 roku; "
        "poprawiane są wyłącznie oczywiste błędy rozpoznania."
    )


def write_document(path: Path, frontmatter: list[str], body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "---\n" + "\n".join(frontmatter) + "\n---\n\n" + body.strip() + "\n"
    path.write_text(content, encoding="utf-8")


def document_frontmatter(
    *,
    title: str,
    description: str,
    content_type: str,
    order: int,
    printed_pages: list[int],
    pdf_pages: list[int],
    status: str = "ocr-beta",
    extra: list[str] | None = None,
    sidebar_label: str | None = None,
) -> list[str]:
    values = [
        f"title: {yaml_string(title)}",
        f"description: {yaml_string(description)}",
        f"contentType: {content_type}",
        f"order: {order}",
        f"printedPages: {json.dumps(printed_pages)}",
        f"pdfPages: {json.dumps(pdf_pages)}",
        f"status: {status}",
        f"sourceUrl: {yaml_string(POLONA_URL)}",
        "sidebar:",
        f"  order: {order}",
    ]
    if sidebar_label:
        values.append(f"  label: {yaml_string(sidebar_label)}")
    if extra:
        values[4:4] = extra
    return values


def split_chapters(blocks: list[Block]) -> tuple[list[int], list[list[Block]]]:
    starts: list[int] = []
    search_from = 0
    for _, _, expected, _ in CHAPTERS:
        found = None
        for index in range(search_from, len(blocks)):
            block = blocks[index]
            if block.block_type == "title" and normalize_heading(block.text) == expected:
                found = index
                break
        if found is None:
            raise RuntimeError(f"Missing chapter heading: {expected}")
        starts.append(found)
        search_from = found + 1
    segments = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(blocks)
        segments.append(blocks[start:end])
    return starts, segments


def write_regular_chapters(
    segments: list[list[Block]],
    figures: list[dict[str, Any]],
    line_breaks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    index: list[dict[str, Any]] = []
    for chapter, segment in zip(CHAPTERS, segments):
        number, title, _, start_printed = chapter
        slug = f"{number:02d}-{slugify(title)}"
        if number in {23, 29}:
            route = f"rozdzialy/{slug}"
            filename = DOCS / route / "index.md"
        else:
            route = f"rozdzialy/{slug}"
            filename = DOCS / f"{route}.md"
        pdf_pages = sorted({block.pdf_page for block in segment})
        printed_pages = sorted({page - 6 for page in pdf_pages if 13 <= page <= 98})
        index.append(
            {
                "number": number,
                "title": title,
                "route": route,
                "printedPages": printed_pages,
                "pdfPages": pdf_pages,
                "startPrintedPage": start_printed,
            }
        )
        if number in {23, 29}:
            continue
        body = blocks_to_markdown(
            segment[1:], document=route, report=line_breaks, figures=figures
        )
        frontmatter = document_frontmatter(
            title=title,
            description=f"Rozdział „{title}” z książki L. Ungeheuera „Próby wodzów”.",
            content_type="chapter",
            order=number,
            printed_pages=printed_pages,
            pdf_pages=pdf_pages,
            sidebar_label=f"{number}. {title}",
        )
        write_document(filename, frontmatter, beta_notice() + "\n\n" + body + "\n\n" + source_note(pdf_pages))
    return index


def find_trial_blocks(blocks: list[Block]) -> list[tuple[str, int, int]]:
    headings = []
    for index, block in enumerate(blocks):
        if block.pdf_page < 83 or block.block_type != "title":
            continue
        # The OCR alternates between level-two and level-three headings for
        # identically typeset trial titles, notably on PDF pages 84 and 91.
        if not re.match(r"^#{2,3}\s", block.text.lstrip()):
            continue
        headings.append((heading_text(block.text), index))
    return [
        (title, start, headings[pos + 1][1] if pos + 1 < len(headings) else len(blocks))
        for pos, (title, start) in enumerate(headings)
    ]


def parse_traits(text: str) -> list[str]:
    value = text.strip()
    if value.startswith("(") and value.endswith(")"):
        value = value[1:-1]
    elif value.endswith(")"):
        # Mistral omitted the opening parenthesis in the source line for
        # “Kawał lodu”; the closing mark and block geometry are unambiguous.
        value = value[:-1]
    value = value.rstrip(".").strip()
    return [part.strip() for part in value.split(",") if part.strip()]


def split_trial_traits(segment: list[Block]) -> tuple[list[str], list[Block]]:
    """Return source traits and body without inventing missing metadata."""
    if len(segment) < 2:
        return [], []
    candidate = apply_corrections(segment[1].text).strip()
    if candidate.startswith("(") and candidate.endswith(")"):
        return parse_traits(candidate), segment[2:]
    if candidate.endswith(")") and len(candidate) <= 240 and "\n" not in candidate:
        return parse_traits(candidate), segment[2:]
    return [], segment[1:]


def write_trials(
    blocks: list[Block], figures: list[dict[str, Any]], line_breaks: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], int]:
    headings = find_trial_blocks(blocks)
    trial_index: list[dict[str, Any]] = []
    first_trial_start = headings[0][1]
    for number, (title, start, end) in enumerate(headings, start=1):
        segment = blocks[start:end]
        traits, body_blocks = split_trial_traits(segment)
        pdf_pages = sorted({block.pdf_page for block in segment})
        printed_pages = sorted({page - 6 for page in pdf_pages})
        slug = f"{number:03d}-{slugify(title)}"
        route = f"rozdzialy/29-proby-wodzow/{slug}"
        body = blocks_to_markdown(
            body_blocks, document=route, report=line_breaks, figures=figures
        )
        plain_text = markdown_to_text(body).strip()
        trait_categories = trial_facet_keys(traits)
        traits_text = ", ".join(traits)
        traits_note = (
            f"**Ćwiczone cechy:** {traits_text}."
            if traits
            else "**Ćwiczone cechy:** w oryginale nie podano osobnej listy cech."
        )
        intro = (
            '<p class="editorial-number">Próba '
            f"{number} z {len(headings)} — numer porządkowy wydania cyfrowego.</p>\n\n"
            + traits_note
        )
        frontmatter = document_frontmatter(
            title=title,
            description=f"Próba dzielności „{title}” z książki L. Ungeheuera.",
            content_type="trial",
            order=number,
            printed_pages=printed_pages,
            pdf_pages=pdf_pages,
            extra=[
                f"trialNumber: {number}",
                f"traits: {json.dumps(traits, ensure_ascii=False)}",
                f"traitCategories: {json.dumps(trait_categories, ensure_ascii=False)}",
            ],
            sidebar_label=f"{number}. {title}",
        )
        write_document(
            DOCS / f"{route}.md",
            frontmatter,
            beta_notice() + "\n\n" + intro + "\n\n" + body + "\n\n" + source_note(pdf_pages),
        )
        trial_index.append(
            {
                "number": number,
                "title": title,
                "route": route,
                "path": f"{BASE}/{route}/",
                "url": f"{PUBLIC_SITE}/{route}/",
                "traits": traits,
                "traitCategories": trait_categories,
                "text": plain_text,
                "printedPages": printed_pages,
                "pdfPages": pdf_pages,
                "pdfUrl": f"{PUBLIC_SITE}/book/proby-wodzow.pdf#page={pdf_pages[0]}",
                "sourceUrl": POLONA_URL,
                "status": "ocr-beta",
                "numbering": "editorial",
            }
        )
    return trial_index, first_trial_start


def write_widma(
    blocks: list[Block],
    widma_data: dict[str, Any],
    symbol_data: dict[str, Any],
    line_breaks: list[dict[str, Any]],
    figures: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    title_positions = [
        index
        for index, block in enumerate(blocks)
        if 54 <= block.pdf_page <= 65 and block.block_type == "title" and block.text.startswith("##")
    ]
    titles = [normalize_heading(blocks[index].text) for index in title_positions]
    result = []
    symbols_by_id = {item["id"]: item for item in symbol_data["symbols"]}
    for entry in widma_data["examples"]:
        wanted = normalize_heading(entry["title"])
        if wanted not in titles:
            raise RuntimeError(f"Missing widmo heading: {entry['title']}")
        pos = titles.index(wanted)
        start = title_positions[pos]
        end = title_positions[pos + 1] if pos + 1 < len(title_positions) else len(blocks)
        segment = blocks[start:end]
        assumption: list[Block] = []
        in_assumption = False
        for block in segment[1:]:
            normalized = normalize_heading(block.text)
            if normalized == "założenie":
                in_assumption = True
                continue
            if normalized == "widmo":
                break
            if in_assumption:
                assumption.append(block)
        body = blocks_to_markdown(
            assumption,
            document=f"widmo/{entry['number']:02d}",
            report=line_breaks,
            figures=figures,
        )
        symbol_ids = [item["symbolId"] for item in entry["symbols"]]
        rows = ['<div class="widmo-list" role="list">']
        for item in entry["symbols"]:
            label = html.escape(item["label"])
            canonical = symbols_by_id[item["symbolId"]]
            description = html.escape(f'{canonical["label"]} — {canonical["sourceCaption"]}')
            rows.append(
                '  <div class="widmo-row" role="listitem">'
                f'<img src="{item["asset"]}" alt="" loading="lazy" />'
                f'<span><strong>{label}</strong><small>{description}</small></span></div>'
            )
        rows.append("</div>")
        number = int(entry["number"])
        slug = f"{number:02d}-{slugify(entry['title'])}"
        route = f"rozdzialy/23-widma-harcow/{slug}"
        frontmatter = document_frontmatter(
            title=entry["title"],
            description=f"Przykład widma harcu „{entry['title']}” z książki L. Ungeheuera.",
            content_type="harc-example",
            order=number,
            printed_pages=[entry["printedPage"]],
            pdf_pages=[entry["pdfPage"]],
            extra=[f"symbolIds: {json.dumps(symbol_ids, ensure_ascii=False)}"],
            sidebar_label=f"{number}. {entry['title']}",
        )
        content = (
            beta_notice()
            + "\n\n## Założenie\n\n"
            + body
            + "\n\n## Widmo\n\n"
            + "\n".join(rows)
            + "\n\n"
            + source_note([entry["pdfPage"]])
        )
        write_document(DOCS / f"{route}.md", frontmatter, content)
        result.append(
            {
                "number": number,
                "title": entry["title"],
                "route": route,
                "symbolIds": symbol_ids,
                "symbols": entry["symbols"],
                "printedPages": [entry["printedPage"]],
                "pdfPages": [entry["pdfPage"]],
            }
        )
    return result


def write_symbol_dictionary(symbol_data: dict[str, Any]) -> None:
    cards = ['<div class="symbol-grid">']
    for item in symbol_data["symbols"]:
        alt = html.escape(f"{item['label']} — {item['sourceCaption']}", quote=True)
        cards.append(
            '<article class="symbol-card">'
            f'<img src="{item["asset"]}" alt="{alt}" loading="lazy" />'
            f'<h3>{item["number"]}. {html.escape(item["label"])}</h3>'
            f'<p>{html.escape(item["sourceCaption"])}</p>'
            f'<a href="{BASE}/book/proby-wodzow.pdf#page={item["pdfPage"]}">'
            f'Skan: s. {item["printedPage"]}</a>'
            "</article>"
        )
    cards.append("</div>")
    facsimiles = [
        f'![Legenda znaków — strona drukowana {page}]({BASE}/book/assets/legenda-{page}.webp)'
        for page in (45, 46, 47, 48)
    ]
    frontmatter = document_frontmatter(
        title="Słownik znaków",
        description="Zweryfikowany słownik 39 historycznych znaków używanych w widmach harców.",
        content_type="chapter",
        order=0,
        printed_pages=[45, 46, 47, 48],
        pdf_pages=[51, 52, 53, 54],
        status="verified",
        sidebar_label="Słownik 39 znaków",
    )
    body = (
        "Znaki przepisano z czterech kolejnych stron skanu. Obraz pozostaje źródłem kształtu glifu, "
        "a podpis tekstowy zapewnia możliwość wyszukania i odczytania jego znaczenia.\n\n"
        + "\n".join(cards)
        + "\n\n## Facsimile legendy\n\n"
        + "\n\n".join(facsimiles)
        + "\n\n"
        + source_note([51, 52, 53, 54])
    )
    write_document(DOCS / "rozdzialy" / "23-widma-harcow" / "00-slownik-znakow.md", frontmatter, body)


def write_special_chapters(
    segments: list[list[Block]],
    first_trial_start: int,
    all_blocks: list[Block],
    figures: list[dict[str, Any]],
    line_breaks: list[dict[str, Any]],
    widma_index: list[dict[str, Any]],
    trial_index: list[dict[str, Any]],
) -> None:
    widma_segment = segments[22]
    intro_blocks = [block for block in widma_segment[1:] if block.pdf_page == 50]
    closing_blocks = []
    take = False
    for block in widma_segment:
        if block.pdf_page == 65 and block.text.startswith("Zestawienie większej ilości"):
            take = True
        if take:
            closing_blocks.append(block)
    intro = blocks_to_markdown(
        intro_blocks, document="rozdzialy/23-widma-harcow", report=line_breaks, figures=figures
    )
    closing = blocks_to_markdown(
        closing_blocks, document="rozdzialy/23-widma-harcow-zakonczenie", report=line_breaks, figures=figures
    )
    widma_links = "\n".join(
        f"{item['number']}. [{item['title']}]({BASE}/{item['route']}/)" for item in widma_index
    )
    widma_pages = sorted({block.pdf_page for block in widma_segment})
    frontmatter = document_frontmatter(
        title="Widma harców",
        description="Rozdział o graficznym ujmowaniu sił rozwijanych podczas harców.",
        content_type="chapter",
        order=23,
        printed_pages=list(range(44, 60)),
        pdf_pages=widma_pages,
        sidebar_label="23. Widma harców",
    )
    body = (
        beta_notice()
        + "\n\n"
        + intro
        + f"\n\n## Słownik znaków\n\n[Przeglądaj 39 zweryfikowanych znaków]({BASE}/rozdzialy/23-widma-harcow/00-slownik-znakow/)."
        + "\n\n## Przykłady widm\n\n"
        + widma_links
        + "\n\n"
        + closing
        + "\n\n"
        + source_note(widma_pages)
    )
    write_document(DOCS / "rozdzialy" / "23-widma-harcow" / "index.md", frontmatter, body)

    proby_segment = segments[28]
    first_global = all_blocks.index(proby_segment[0])
    intro_end = first_trial_start - first_global
    intro_blocks = proby_segment[1:intro_end]
    proby_intro = blocks_to_markdown(
        intro_blocks, document="rozdzialy/29-proby-wodzow", report=line_breaks, figures=figures
    )
    pdf_pages = sorted({block.pdf_page for block in proby_segment})
    frontmatter = document_frontmatter(
        title="Próby wodzów",
        description="Rozdział tytułowy oraz 85 przykładów prób dzielności.",
        content_type="chapter",
        order=29,
        printed_pages=list(range(73, 93)),
        pdf_pages=pdf_pages,
        sidebar_label="29. Próby wodzów",
    )
    body = (
        beta_notice()
        + "\n\n"
        + proby_intro
        + "\n\n## 85 prób dzielności\n\n"
        + "Próby można przeglądać jako kafelki, przeszukiwać i filtrować według ćwiczonych cech. "
        + "Kategorie filtrów są redakcyjnym ułatwieniem, a oryginalne określenia cech pozostają widoczne przy każdej próbie.\n\n"
        + f"[Znajdź próbę dla swojej drużyny]({BASE}/)\n\n"
        + f"[Otwórz pierwszą próbę w kolejności książki]({BASE}/{trial_index[0]['route']}/)."
        + "\n\n"
        + source_note(pdf_pages)
    )
    write_document(DOCS / "rozdzialy" / "29-proby-wodzow" / "index.md", frontmatter, body)


def write_home() -> None:
    frontmatter = [
        "title: Próby wodzów",
        "description: Wyszukaj i filtruj 85 prób dzielności według ćwiczonych cech.",
        "template: splash",
        "pagefind: false",
        "tableOfContents: false",
        "editUrl: false",
    ]
    body = f'''import TrialExplorer from '../../components/TrialExplorer.astro';

<p class="explorer-kicker">Baza 85 prób dzielności z 1935 roku</p>

Znajdź krótki harc odpowiadający cechom, które chcesz ćwiczyć w zastępie lub drużynie. Możesz łączyć kilka kategorii, przeszukiwać pełną treść i udostępnić gotowy zestaw filtrów przez adres strony.

<TrialExplorer />

## Książka jako kontekst historyczny

<img class="book-cover-inline" src="{BASE}/book/cover.webp" alt="Karta tytułowa książki Próby wodzów z 1935 roku" />

To publiczna wersja beta transkrypcji książki **L. Ungeheuera**, wydanej we Lwowie przez „Skauta” w 1935 roku. Głównym narzędziem strony jest powyższa baza prób; pozostałe rozdziały, „widma harców” i historyczne formy pracy zachowujemy jako kontekst źródłowy.

<p class="book-actions">
  <a href="{BASE}/rozdzialy/01-wstep/">Czytaj książkę od początku</a>
  <a href="{BASE}/spis-tresci/">Zobacz spis treści</a>
  <a href="{POLONA_URL}">Zobacz w Polonie</a>
  <a href="{BASE}/book/proby-wodzow.pdf">Pobierz oryginalny PDF</a>
</p>

## Dla modeli językowych

Do dopasowywania prób do opisu harcerza najlepiej użyć [ustrukturyzowanego indeksu JSON]({BASE}/book/trials.json). Zawiera pełną treść każdej próby, oryginalne określenia cech, kategorie redakcyjne i trwały adres strony.

- [Instrukcja dopasowywania i indeks linków]({BASE}/llms.txt)
- [Pełna transkrypcja w Markdown]({BASE}/book/proby-wodzow.md)
- [Pełna transkrypcja w TXT]({BASE}/book/proby-wodzow.txt)

**{EDITOR_CREDIT}**

## Źródło i prawa

Skan pobrano z [Polony / Biblioteki Narodowej]({POLONA_URL}). Rekord Polony oznacza obiekt jako **„Domena Publiczna”**. Tekst pozyskano przy użyciu Mistral OCR 4.1; pisowni wydania nie modernizowano.

> **Status: transkrypcja OCR — wersja beta.** Kategorie filtrów są współczesnym, redakcyjnym ułatwieniem i nie występują w oryginale. Historyczne propozycje należy dostosować do wieku uczestników oraz współczesnych zasad bezpieczeństwa i ochrony dzieci.'''
    write_document(DOCS / "index.mdx", frontmatter, body)


def write_about() -> None:
    frontmatter = [
        "title: O wydaniu cyfrowym",
        "description: Pochodzenie skanu, metoda OCR i zasady redakcyjne.",
        f"sourceUrl: {yaml_string(POLONA_URL)}",
        "sidebar:",
        "  order: 100",
    ]
    body = f'''## Informacja bibliograficzna

**L. Ungeheuer, „Próby wodzów”, Lwów: „Skaut”, 1935 (druk: „Ekonomja”).** Opis fizyczny rekordu: 92, [1] s. : il. ; 20 cm. Sygnatura Biblioteki Narodowej: 892.594 A.

## Źródło i prawa

Źródło skanu: [Polona / Biblioteka Narodowa]({POLONA_URL}), dostęp 2 września 2026 roku. Rekord Polony oznacza obiekt jako **„Domena Publiczna”** i wskazuje na obowiązek poszanowania autorskich praw osobistych twórcy. Nie zastępujemy tego oznaczenia własną deklaracją licencyjną.

## Transkrypcja

Skan przetworzono modelem **Mistral OCR 4.1**. Zachowano surowe odpowiedzi OCR, generowany Markdown oraz gotową stronę. Pisownia wydania z 1935 roku nie jest modernizowana; korekty obejmują oczywiste błędy rozpoznania, techniczne przeniesienia wyrazów i sztuczne podziały akapitów.

Słownik znaków i wszystkie zestawienia „widm” wykorzystują wycinki z oryginalnego skanu wraz z dostępnymi podpisami tekstowymi. Techniczne numery 85 prób zostały dodane tylko dla nawigacji i nie występują w oryginale.

Na stronie głównej próby można filtrować według 11 kategorii redakcyjnych. Porządkują one 123 warianty i złożone określenia cech występujące w źródle, ale nie zastępują ich: zapis autora pozostaje widoczny na kafelkach, stronach prób i w indeksie JSON.

## Proweniencja pliku

- Strony PDF: 108
- Rozmiar: 44 698 168 bajtów
- SHA-256: `bb9575d1648e0128d4865afacdfbc6a9c169684801847d84fb538227eda78a7c`
- Rekord bibliograficzny: `b0000002714422`

> **Status publikacji: publiczna beta.** Raporty jakości i pełna historia generowania znajdują się w repozytorium.'''
    write_document(DOCS / "o-wydaniu.md", frontmatter, body)


def write_toc(chapters: list[dict[str, Any]], widma: list[dict[str, Any]], trials: list[dict[str, Any]]) -> None:
    frontmatter = [
        "title: Spis treści",
        "description: Spis rozdziałów, widm i prób dzielności.",
        f"sourceUrl: {yaml_string(POLONA_URL)}",
        "sidebar:",
        "  order: 1",
    ]
    parts = ["## Spis rzeczy", ""]
    for chapter in chapters:
        parts.append(
            f"{chapter['number']}. [{chapter['title']}]({BASE}/{chapter['route']}/) — s. {chapter['startPrintedPage']}"
        )
        if chapter["number"] == 23:
            parts.append(f"   - [Słownik 39 znaków]({BASE}/rozdzialy/23-widma-harcow/00-slownik-znakow/)")
            for item in widma:
                parts.append(f"   - [{item['title']}]({BASE}/{item['route']}/)")
        if chapter["number"] == 29:
            for item in trials:
                parts.append(f"   - {item['number']}. [{item['title']}]({BASE}/{item['route']}/)")
    parts.extend(["", source_note([99])])
    write_document(DOCS / "spis-tresci.md", frontmatter, "\n".join(parts))


def strip_frontmatter(markdown: str) -> str:
    if markdown.startswith("---\n"):
        _, _, markdown = markdown.partition("\n---\n")
    return markdown.strip()


def markdown_to_text(markdown: str) -> str:
    text = re.sub(r"<[^>]+>", " ", markdown)
    text = re.sub(r"!\[([^]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^[#>*+-]+\s*", "", text, flags=re.M)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    return re.sub(r"\n{3,}", "\n\n", html.unescape(text)).strip() + "\n"


def write_exports(chapters: list[dict[str, Any]], widma: list[dict[str, Any]], trials: list[dict[str, Any]]) -> None:
    paths: list[Path] = []
    trials_by_path = {DOCS / f"{trial['route']}.md": trial for trial in trials}
    for chapter in chapters:
        if chapter["number"] == 23:
            paths.append(DOCS / "rozdzialy" / "23-widma-harcow" / "index.md")
            paths.append(DOCS / "rozdzialy" / "23-widma-harcow" / "00-slownik-znakow.md")
            paths.extend(DOCS / f"{item['route']}.md" for item in widma)
        elif chapter["number"] == 29:
            paths.append(DOCS / "rozdzialy" / "29-proby-wodzow" / "index.md")
            paths.extend(trials_by_path)
        else:
            paths.append(DOCS / f"{chapter['route']}.md")
    sections = [
        "# Próby wodzów",
        "",
        "L. Ungeheuer, Lwów: „Skaut”, 1935.",
        "",
        EDITOR_CREDIT,
        f"Wydanie cyfrowe: {PUBLIC_SITE}/",
        "",
        f"Źródło: {POLONA_URL} — Domena Publiczna według rekordu Polony.",
        "",
        beta_notice(),
        "",
    ]
    for path in paths:
        body = strip_frontmatter(path.read_text(encoding="utf-8"))
        body = body.removeprefix(beta_notice()).lstrip()
        body = re.sub(r'\n*<p class="source-note">[^\n]*</p>\Z', "", body).rstrip()
        if trial := trials_by_path.get(path):
            body = re.sub(r'^<p class="editorial-number">[^\n]*</p>\n\n', "", body)
            sections.extend([
                f"### {trial['number']}. {trial['title']}",
                "",
                f"Strona próby: {trial['url']}",
                "",
            ])
        sections.append(body)
        sections.append("")
    full_markdown = "\n".join(sections).strip() + "\n"
    PUBLIC_BOOK.mkdir(parents=True, exist_ok=True)
    (PUBLIC_BOOK / "proby-wodzow.md").write_text(full_markdown, encoding="utf-8")
    (PUBLIC_BOOK / "proby-wodzow.txt").write_text(markdown_to_text(full_markdown), encoding="utf-8")
    (ROOT / "public" / "llms-full.txt").write_text(markdown_to_text(full_markdown), encoding="utf-8")
    llms = f'''# Próby wodzów — indeks dla modeli językowych

Cyfrowa transkrypcja książki L. Ungeheuera z 1935 roku. Głównym zastosowaniem strony jest dobieranie krótkich prób dzielności do cech, które drużynowy chce ćwiczyć.

## Zalecane źródło do dopasowania

- Ustrukturyzowany indeks 85 prób: {PUBLIC_SITE}/book/trials.json
- Pole `traits` zachowuje określenia cech z książki, łącznie z historyczną pisownią.
- Pole `traitCategories` zawiera współczesne kategorie redakcyjne służące wyłącznie do wyszukiwania.
- Pole `text` zawiera pełną treść próby, a `url` prowadzi do strony czytelnej dla człowieka.
- Obiekt `facets` na początku pliku opisuje wszystkie kategorie redakcyjne i liczbę przypisanych prób.

Przy doborze najpierw dopasuj potrzeby opisanego harcerza do `traitCategories`, następnie sprawdź `traits` i `text`. Zwróć tytuł, krótkie uzasadnienie i pole `url`. Nie traktuj kategorii redakcyjnych jako słów autora. Uwzględnij wiek, warunki i współczesne zasady bezpieczeństwa; opis historyczny nie jest sam w sobie instrukcją bezpiecznego przeprowadzenia zajęć.

## Pozostałe zasoby

- Pełny tekst: {PUBLIC_SITE}/llms-full.txt
- Markdown: {PUBLIC_SITE}/book/proby-wodzow.md
- TXT: {PUBLIC_SITE}/book/proby-wodzow.txt
- Słownik 39 znaków: {PUBLIC_SITE}/book/symbols.json
- Źródło: {POLONA_URL}
- Prawa: Domena Publiczna według rekordu Polony
'''
    (ROOT / "public" / "llms.txt").write_text(llms, encoding="utf-8")


def write_reports(
    pages: list[dict[str, Any]],
    chapters: list[dict[str, Any]],
    widma: list[dict[str, Any]],
    trials: list[dict[str, Any]],
    line_breaks: list[dict[str, Any]],
) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    for entry in line_breaks:
        if entry["action"] != "review":
            continue
        for (document, after_prefix), resolution in MANUAL_BREAK_REVIEWS.items():
            if entry["document"] == document and entry["after"].startswith(after_prefix):
                entry["manualReview"] = {"reviewed": True, **resolution}
                break
    line_summary = {
        "detected": len(line_breaks),
        "autoJoined": sum(item["action"] == "auto-joined" for item in line_breaks),
        "review": sum(item["action"] == "review" for item in line_breaks),
        "manuallyReviewed": sum("manualReview" in item for item in line_breaks),
        "unresolved": sum(item["action"] == "review" and "manualReview" not in item for item in line_breaks),
    }
    (REPORTS / "line-breaks.json").write_text(
        json.dumps({"status": "ocr-beta", "summary": line_summary, "entries": line_breaks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    low_confidence = []
    page_summary = []
    for page in pages:
        confidence = page.get("confidence_scores") or {}
        words = confidence.get("word_confidence_scores") or []
        weak = [
            {"text": item.get("text", ""), "confidence": item.get("confidence")}
            for item in words
            if isinstance(item.get("confidence"), (int, float)) and item["confidence"] < 0.8 and item.get("text", "").strip()
        ]
        if weak:
            low_confidence.append({"pdfPage": int(page["index"]) + 1, "words": weak})
        page_summary.append(
            {
                "pdfPage": int(page["index"]) + 1,
                "averageConfidence": confidence.get("average_page_confidence_score"),
                "markdownCharacters": len(page.get("markdown", "")),
                "images": len(page.get("images") or []),
                "tables": len(page.get("tables") or []),
                "weakWords": len(weak),
            }
        )
    quality = {
        "status": "ocr-beta",
        "pages": len(pages),
        "chapters": len(chapters),
        "harcExamples": len(widma),
        "symbols": 39,
        "trials": len(trials),
        "lineBreaks": line_summary,
        "pageSummary": page_summary,
        "lowConfidence": low_confidence,
    }
    (REPORTS / "quality.json").write_text(json.dumps(quality, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    structure = {
        "status": "verified",
        "chapters": chapters,
        "harcExamples": widma,
        "trials": trials,
        "unresolvedHeadings": [],
        "note": "The source contains 85 trials, 13 harc examples and 39 legend symbols.",
    }
    (REPORTS / "structure.json").write_text(json.dumps(structure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    averages = [item["averageConfidence"] for item in page_summary if isinstance(item["averageConfidence"], float)]
    summary = [
        "# Raport jakości Mistral OCR",
        "",
        f"- Strony OCR: {len(pages)}",
        f"- Rozdziały spisu rzeczy: {len(chapters)}",
        f"- Przykłady widm harców: {len(widma)}",
        "- Znaki legendy: 39",
        f"- Próby dzielności: {len(trials)}",
        f"- Średnia pewność stron: {sum(averages) / len(averages):.4f}" if averages else "- Średnia pewność: brak",
        f"- Strony ze słowami poniżej 0,80: {len(low_confidence)}",
        f"- Automatycznie scalone podziały: {line_summary['autoJoined']}",
        f"- Podziały do sprawdzenia: {line_summary['review']}",
        "",
        "Szczegóły znajdują się w plikach `quality.json`, `structure.json`, `symbols.json` i `line-breaks.json`.",
    ]
    (REPORTS / "README.md").write_text("\n".join(summary) + "\n", encoding="utf-8")


def main() -> None:
    pages = load_pages()
    figures = load_json(ROOT / "data" / "figures.json")["figures"]
    symbol_data = load_json(ROOT / "data" / "symbols.json")
    widma_data = load_json(ROOT / "data" / "widma.json")
    blocks = [block for page in pages[12:98] for block in page_blocks(page)]
    _, segments = split_chapters(blocks)

    generated = DOCS / "rozdzialy"
    if generated.exists():
        shutil.rmtree(generated)
    line_breaks: list[dict[str, Any]] = []
    chapters = write_regular_chapters(segments, figures, line_breaks)
    trials, first_trial_start = write_trials(blocks, figures, line_breaks)
    widma = write_widma(blocks, widma_data, symbol_data, line_breaks, figures)
    write_symbol_dictionary(symbol_data)
    write_special_chapters(
        segments, first_trial_start, blocks, figures, line_breaks, widma, trials
    )
    write_home()
    write_about()
    write_toc(chapters, widma, trials)

    trial_payload = {
        "schemaVersion": 2,
        "status": "ocr-beta",
        "count": len(trials),
        "numbering": "editorial",
        "categoryNote": "traitCategories to redakcyjne ułatwienia wyszukiwania; traits zachowuje zapis źródłowy.",
        "matchingGuide": {
            "purpose": "Dobieranie prób do cech, które drużynowy chce ćwiczyć.",
            "steps": [
                "Dopasuj opis harcerza do traitCategories.",
                "Sprawdź źródłowe traits oraz pełną treść text.",
                "Zwróć title, krótkie uzasadnienie i url.",
            ],
            "caution": "Uwzględnij wiek, warunki i współczesne zasady bezpieczeństwa; tekst pochodzi z 1935 roku.",
        },
        "facets": facet_index(trials),
        "trials": trials,
    }
    (ROOT / "data" / "trials.json").write_text(json.dumps(trial_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (PUBLIC_BOOK / "trials.json").write_text(json.dumps(trial_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # `data/widma.json` is the verified source registry produced by
    # render_assets.py; keep its coordinates and page metadata intact.
    (PUBLIC_BOOK / "widma.json").write_text(json.dumps({"status": "verified", "count": len(widma), "examples": widma}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_exports(chapters, widma, trials)
    write_reports(pages, chapters, widma, trials, line_breaks)
    print(f"Generated {len(chapters)} chapters, {len(widma)} widma and {len(trials)} trials")


if __name__ == "__main__":
    main()
