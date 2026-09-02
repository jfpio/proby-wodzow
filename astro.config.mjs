import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const repository = 'https://github.com/jfpio/proby-wodzow';
const publicSite = 'https://jfpio.github.io/proby-wodzow';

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
            { autogenerate: { directory: 'rozdzialy' } },
          ],
        },
        { label: 'O wydaniu cyfrowym', slug: 'o-wydaniu' },
      ],
    }),
  ],
});
