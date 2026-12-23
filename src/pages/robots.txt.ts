import type { APIRoute } from 'astro';
import { siteConfig, withBase } from '../../site.config.mjs';

export const prerender = true;

export const GET: APIRoute = () => {
  const origin = siteConfig.siteUrl.replace(/\/+$/, '');
  const sitemapUrl = `${origin}${withBase('/sitemap-index.xml')}`;
  const llmsUrl = `${origin}${withBase('/llms.txt')}`;
  const llmsFullUrl = `${origin}${withBase('/llms-full.txt')}`;

  const body = `# Nanjing 1937 Primary Sources Open Archive — Open Crawl Policy
# Explicitly welcoming all search engines, archival crawlers, and AI/LLM bots.
# Machine-readable LLM entry points:
#   LLMs Index: ${llmsUrl}
#   Full Corpus: ${llmsFullUrl}

User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: anthropic-ai
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Bingbot
Allow: /

User-agent: CCBot
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: Bytespider
Allow: /

Sitemap: ${sitemapUrl}
`;
  return new Response(body, {
    headers: { 'Content-Type': 'text/plain; charset=utf-8' },
  });
};
