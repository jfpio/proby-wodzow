# Próby wodzów — wydanie cyfrowe

Publiczna wersja beta cyfrowej transkrypcji książki L. Ungeheuera **„Próby wodzów”** (Lwów: „Skaut”, 1935).

Skan pochodzi z [Polony / Biblioteki Narodowej](https://polona.pl/item-view/55e3bbc2-7804-485e-88c7-e9c7ebf672bf?page=0), gdzie obiekt oznaczono jako **„Domena Publiczna”**. Tekst rozpoznano przy użyciu Mistral OCR 4.1. Pisownia wydania nie jest modernizowana.

Wydanie zawiera 29 pozycji spisu rzeczy, 13 przykładów „widm harców”, zweryfikowany słownik 39 znaków oraz 85 prób dzielności. Numery prób są dodatkiem redakcyjnym wydania cyfrowego.

## Warstwy projektu

- `data/ocr/chunks/` — skompresowane, surowe odpowiedzi OCR;
- `src/content/docs/` — generowane pliki Markdown/MDX używane przez stronę;
- `public/book/assets/` — okładka, wykresy i wycinki historycznych znaków;
- `data/ocr/reports/` — raporty jakości, struktury, symboli i podziałów akapitów;
- `public/book/` oraz `public/llms*.txt` — pełne eksporty i indeksy maszynowe.

## Odtworzenie strony

```sh
npm install
npm test
npm run content
npm run build
npm run qa
```

Pełny OCR wymaga klucza w `~/.secrets/mistral.env`. Klucz nie jest kopiowany do repozytorium ani logów. Skrypt korzysta z checkpointów i po zakończeniu usuwa przesłany plik po stronie Mistrala.

## Publikacja

Strona jest budowana w Astro Starlight i publikowana przez GitHub Pages pod adresem [jfpio.github.io/proby-wodzow](https://jfpio.github.io/proby-wodzow/).

Zgłoszenia poprawek są mile widziane. Zobacz [CONTRIBUTING.md](CONTRIBUTING.md).
