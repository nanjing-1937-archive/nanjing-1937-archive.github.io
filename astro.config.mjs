import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { siteConfig } from './site.config.mjs';

export default defineConfig({
  site: siteConfig.siteUrl,
  base: siteConfig.basePath,
  trailingSlash: 'ignore',
  integrations: [
    starlight({
      title: {
        'zh-CN': '1937 南京原始档案开源索引库',
        en: 'Nanjing 1937 Primary Sources Archive',
        ja: '1937年 南京一次史料オープンアーカイブ',
      },
      description:
        'An anonymous, read-only, trilingual open-source archival index of 155 verified primary records across 14 international repositories (1937–2026), with strict public-domain vs. external-link copyright separation.',
      defaultLocale: 'zh',
      locales: {
        zh: { label: '中文', lang: 'zh-CN' },
        en: { label: 'English', lang: 'en' },
        ja: { label: '日本語', lang: 'ja' },
      },
      social: [
        {
          icon: 'github',
          label: 'GitHub Repository',
          href: siteConfig.repoUrl,
        },
      ],
      customCss: ['./src/styles/archive-theme.css'],
      head: [
        {
          tag: 'meta',
          attrs: {
            name: 'robots',
            content: 'index, follow',
          },
        },
        {
          tag: 'link',
          attrs: {
            rel: 'alternate',
            type: 'text/plain',
            title: 'LLMs.txt Archival Index',
            href: `${siteConfig.basePath === '/' ? '' : siteConfig.basePath}/llms.txt`,
          },
        },
        {
          tag: 'script',
          attrs: { type: 'application/ld+json' },
          content: JSON.stringify({
            '@context': 'https://schema.org',
            '@type': 'Dataset',
            name: 'Nanjing 1937 Primary Sources Open Archive (155 Verified Records)',
            alternateName: [
              '1937 南京原始档案开源索引库',
              '1937年 南京一次史料オープンアーカイブ',
            ],
            description:
              'Anonymous, read-only, trilingual open archival catalog of 155 verified primary historical and empirical records across 14 international archives (251 hosted public-domain/CC-BY scans and 78 external archive link-only records), plus WGS-84 spatial matrix and Dec 13–18, 1937 solar ephemeris.',
            version: siteConfig.archiveVersion,
            url: `${siteConfig.siteUrl}${siteConfig.basePath === '/' ? '' : siteConfig.basePath}/`,
            identifier: siteConfig.zenodoDoi,
            license: 'https://creativecommons.org/licenses/by/4.0/',
            inLanguage: ['zh-CN', 'en', 'ja'],
            isAccessibleForFree: true,
            creator: {
              '@type': 'Organization',
              name: 'Nanjing 1937 Primary Sources Archival Project (Anonymous Collective)',
            },
            temporalCoverage: '1937-11-22/2026-12-22',
            spatialCoverage: {
              '@type': 'Place',
              name: 'Nanjing, China',
              geo: {
                '@type': 'GeoCoordinates',
                latitude: 32.05269,
                longitude: 118.778082,
              },
            },
            distribution: [
              {
                '@type': 'DataDownload',
                encodingFormat: 'application/json',
                contentUrl: `${siteConfig.siteUrl}${siteConfig.basePath === '/' ? '' : siteConfig.basePath}/data/nanjing_1937_155_index.json`,
              },
              {
                '@type': 'DataDownload',
                encodingFormat: 'text/plain',
                contentUrl: `${siteConfig.siteUrl}${siteConfig.basePath === '/' ? '' : siteConfig.basePath}/llms-full.txt`,
              },
            ],
          }),
        },
      ],
      sidebar: [
        {
          label: '核心索引',
          translations: {
            en: 'Core Index',
            ja: '主要インデックス',
          },
          items: [
            {
              label: '档案工作台首页',
              translations: { en: 'Archival Workbench', ja: 'アーカイブ概要' },
              slug: 'index',
            },
            {
              label: '155 项原始档案交互总表',
              translations: {
                en: '155 Verified Records Catalog',
                ja: '155件 検証済み一次史料総覧',
              },
              slug: 'catalog',
            },
            {
              label: '方法论与红队验证边界',
              translations: {
                en: 'Methodology & Verification Boundaries',
                ja: '方法論と検証境界の透明開示',
              },
              slug: 'methodology',
            },
          ],
        },
        {
          label: '六大跨馆交叉证据链',
          translations: {
            en: 'Six Cross-Archival Chains',
            ja: '六大クロスアーカイブ検証鎖',
          },
          items: [
            {
              label: '01 · 破城 4–8 天荷报越洋电讯',
              translations: {
                en: '01 · Dutch Press Dispatches (Days 4–8)',
                ja: '01 · 陥落4〜8日後のオランダ紙外電',
              },
              slug: 'chains/01-dutch-press',
            },
            {
              label: '02 · 封杀柯达与投降烧档证明',
              translations: {
                en: '02 · Kodak Film Ban & Surrender Burning',
                ja: '02 · コダック現像禁止と敗戦時焼却証明',
              },
              slug: 'chains/02-kodak-ban-burning',
            },
            {
              label: '03 · 600.7m 安全区空间矩阵',
              translations: {
                en: '03 · 600.7m Safety Zone Spatial Matrix',
                ja: '03 · 600.7m 安全区空間マトリクス',
              },
              slug: 'chains/03-spatial-matrix',
            },
            {
              label: '04 · 百子亭 "yesterday" 24h 锁松井',
              translations: {
                en: '04 · Baiziting "yesterday" 24h Lock',
                ja: '04 · 百子亭「yesterday」24時間照合',
              },
              slug: 'chains/04-baiziting-yesterday',
            },
            {
              label: '05 · 数学比值与 43,071 流水对账',
              translations: {
                en: '05 · Forensic Ratios & 43,071 Audit',
                ja: '05 · 戦果統計と43,071体埋葬台帳照合',
              },
              slug: 'chains/05-math-burial-audit',
            },
            {
              label: '06 · 五国档案与司法终审闭环',
              translations: {
                en: '06 · Five-Nation Archives & Final Rulings',
                ja: '06 · 五カ国公文書と司法終審確定',
              },
              slug: 'chains/06-five-nation-judicial',
            },
          ],
        },
        {
          label: '科学附录与版权合规',
          translations: {
            en: 'Appendices & Compliance',
            ja: '科学付録と著作権・法令遵守',
          },
          items: [
            {
              label: '空间矩阵与 1937 太阳星历',
              translations: {
                en: 'Spatial Matrix & 1937 Solar Ephemeris',
                ja: 'WGS-84 空間行列と1937年太陽暦',
              },
              slug: 'appendix/spatial-solar',
            },
            {
              label: '版权分轨、署名总账与 DMCA 合规',
              translations: {
                en: 'Copyright Split, Attribution & DMCA',
                ja: '著作権分離・出典台帳とDMCA遵守',
              },
              slug: 'compliance/copyright-dmca',
            },
          ],
        },
      ],
    }),
  ],
});
