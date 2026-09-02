import { defineCollection, z } from 'astro:content';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        contentType: z.enum(['chapter', 'harc-example', 'trial']).optional(),
        order: z.number().int().nonnegative().optional(),
        trialNumber: z.number().int().min(1).max(85).optional(),
        traits: z.array(z.string()).optional(),
        traitCategories: z.array(z.string()).optional(),
        symbolIds: z.array(z.string()).optional(),
        printedPages: z.array(z.number().int().positive()).optional(),
        pdfPages: z.array(z.number().int().positive()).optional(),
        status: z.enum(['ocr-beta', 'verified']).optional(),
        sourceUrl: z.string().url().optional(),
      }),
    }),
  }),
};
