# Poprawianie transkrypcji

Dziękujemy za pomoc przy publicznej becie „Prób wodzów”.

- Zachowuj pisownię i interpunkcję wydania z 1935 roku.
- Poprawiaj wyłącznie oczywiste błędy OCR, techniczne przeniesienia wyrazów i błędne podziały akapitów.
- Porównuj zmianę z lokalnym PDF-em; każda strona tekstu zawiera odsyłacz do właściwej strony skanu.
- Nie zastępuj historycznych znaków współczesnymi ikonami. Rejestr w `data/symbols.json` i mapowania w `data/widma.json` opierają się na wycinkach źródłowych.
- Pliki w `src/content/docs/` są generowane. Trwałe korekty wprowadzaj w `scripts/build_content.py`, aby następne generowanie ich nie usunęło.

Przed wysłaniem zmiany uruchom:

```sh
npm test
npm run content
npm run build
npm run qa
```
