import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const repository = 'https://github.com/jfpio/proby-wodzow';
const publicSite = 'https://jfpio.github.io/proby-wodzow';

const chaptersBeforeWidma = [
  { label: '1. Wstęp', slug: 'rozdzialy/01-wstep' },
  { label: '2. Harcerstwo', slug: 'rozdzialy/02-harcerstwo' },
  { label: '3. Marzenie', slug: 'rozdzialy/03-marzenie' },
  { label: '4. Ideał-szczęście', slug: 'rozdzialy/04-ideal-szczescie' },
  { label: '5. Siła', slug: 'rozdzialy/05-sila' },
  { label: '6. Dzielność', slug: 'rozdzialy/06-dzielnosc' },
  { label: '7. Harc', slug: 'rozdzialy/07-harc' },
  { label: '8. Plan', slug: 'rozdzialy/08-plan' },
  { label: '9. Złudy', slug: 'rozdzialy/09-zludy' },
  { label: '10. Warunek', slug: 'rozdzialy/10-warunek' },
  { label: '11. Harce ducha', slug: 'rozdzialy/11-harce-ducha' },
  { label: '12. Światopogląd', slug: 'rozdzialy/12-swiatopoglad' },
  { label: '13. Technika', slug: 'rozdzialy/13-technika' },
  { label: '14. Specjalizacja', slug: 'rozdzialy/14-specjalizacja' },
  { label: '15. Spirala pracy', slug: 'rozdzialy/15-spirala-pracy' },
  { label: '16. Pomysły', slug: 'rozdzialy/16-pomysly' },
  { label: '17. Projekt', slug: 'rozdzialy/17-projekt' },
  { label: '18. Bogu', slug: 'rozdzialy/18-bogu' },
  { label: '19. Polsce', slug: 'rozdzialy/19-polsce' },
  { label: '20. Bliźnim', slug: 'rozdzialy/20-bliznim' },
  { label: '21. Sobie', slug: 'rozdzialy/21-sobie' },
  { label: '22. Puszczaństwo', slug: 'rozdzialy/22-puszczanstwo' },
];

const widmaExamples = [
  { label: '1. Puszczański obóz zastępu', slug: 'rozdzialy/23-widma-harcow/01-puszczanski-oboz-zastepu' },
  { label: '2. Bójka', slug: 'rozdzialy/23-widma-harcow/02-bojka' },
  { label: '3. Wycieczka z przeprawą', slug: 'rozdzialy/23-widma-harcow/03-wycieczka-z-przeprawa' },
  { label: '4. Gawęda', slug: 'rozdzialy/23-widma-harcow/04-gaweda' },
  { label: '5. Wieczornica – kulig', slug: 'rozdzialy/23-widma-harcow/05-wieczornica-kulig' },
  { label: '6. Wyprawa wysokogórska', slug: 'rozdzialy/23-widma-harcow/06-wyprawa-wysokogorska' },
  { label: '7. Górska wyprawa narciarska', slug: 'rozdzialy/23-widma-harcow/07-gorska-wyprawa-narciarska' },
  { label: '8. Siatkówka', slug: 'rozdzialy/23-widma-harcow/08-siatkowka' },
  { label: '9. Budowa obozu zastępu', slug: 'rozdzialy/23-widma-harcow/09-budowa-obozu-zastepu' },
  { label: '10. Budowa szybowca', slug: 'rozdzialy/23-widma-harcow/10-budowa-szybowca' },
  { label: '11. Zdobycie fortecy', slug: 'rozdzialy/23-widma-harcow/11-zdobycie-fortecy' },
  { label: '12. Gra świetlicowa', slug: 'rozdzialy/23-widma-harcow/12-gra-swietlicowa' },
  { label: '13. Wywiad terenu', slug: 'rozdzialy/23-widma-harcow/13-wywiad-terenu' },
];

const chaptersAfterWidma = [
  { label: '24. Kult', slug: 'rozdzialy/24-kult' },
  { label: '25. Obrzędy', slug: 'rozdzialy/25-obrzedy' },
  { label: '26. Zbiórka', slug: 'rozdzialy/26-zbiorka' },
  { label: '27. Elita', slug: 'rozdzialy/27-elita' },
  { label: '28. Wódz', slug: 'rozdzialy/28-wodz' },
  { label: '29. Próby wodzów', slug: 'rozdzialy/29-proby-wodzow' },
];

export default defineConfig({
  site: 'https://jfpio.github.io',
  base: '/proby-wodzow',
  integrations: [
    starlight({
      title: 'Próby wodzów',
      description: 'Wyszukaj i filtruj 85 prób dzielności według ćwiczonych cech.',
      favicon: '/book/favicon.png',
      customCss: ['./src/styles/book.css'],
      locales: { root: { label: 'Polski', lang: 'pl' } },
      social: [{ icon: 'github', label: 'Repozytorium GitHub', href: repository }],
      editLink: { baseUrl: `${repository}/edit/main/` },
      lastUpdated: true,
      pagination: true,
      credits: true,
      head: [
        { tag: 'meta', attrs: { property: 'og:type', content: 'book' } },
        { tag: 'meta', attrs: { property: 'og:site_name', content: 'Próby wodzów' } },
        { tag: 'meta', attrs: { property: 'og:image', content: `${publicSite}/book/cover.png` } },
        { tag: 'meta', attrs: { name: 'twitter:card', content: 'summary_large_image' } },
        { tag: 'meta', attrs: { name: 'twitter:image', content: `${publicSite}/book/cover.png` } },
        {
          tag: 'link',
          attrs: {
            rel: 'alternate',
            type: 'text/plain',
            title: 'Pełna transkrypcja dla modeli językowych',
            href: `${publicSite}/llms-full.txt`,
          },
        },
        {
          tag: 'link',
          attrs: {
            rel: 'alternate',
            type: 'text/markdown',
            title: 'Pełna transkrypcja Markdown',
            href: `${publicSite}/book/proby-wodzow.md`,
          },
        },
      ],
      sidebar: [
        { label: 'Znajdź próbę', slug: 'index' },
        {
          label: 'Kontekst historyczny',
          collapsed: true,
          items: [
            { label: 'Spis treści', slug: 'spis-tresci' },
            ...chaptersBeforeWidma,
            {
              label: '23. Widma harców',
              collapsed: true,
              items: [
                { label: 'Wprowadzenie', slug: 'rozdzialy/23-widma-harcow' },
                { label: 'Słownik 39 znaków', slug: 'rozdzialy/23-widma-harcow/00-slownik-znakow' },
                ...widmaExamples,
              ],
            },
            ...chaptersAfterWidma,
          ],
        },
        { label: 'O wydaniu cyfrowym', slug: 'o-wydaniu' },
      ],
    }),
  ],
});
