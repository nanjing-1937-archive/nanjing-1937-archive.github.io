/**
 * Centralized anonymous configuration for the Nanjing 1937 Primary Sources Open Archive.
 * Replace GITHUB_ORG, GITHUB_REPO, SITE_URL, BASE_PATH, or ZENODO_DOI here before pushing
 * (or let .github/workflows/deploy.yml resolve SITE_URL & BASE_PATH automatically on GitHub Pages).
 */

const GITHUB_ORG = process.env.ARCHIVE_GITHUB_ORG || 'nanjing-1937-archive';
const GITHUB_REPO = process.env.ARCHIVE_GITHUB_REPO || 'nanjing-1937-archive.github.io';
const SITE_URL = process.env.ARCHIVE_SITE_URL || `https://${GITHUB_ORG}.github.io`;
const BASE_PATH =
  process.env.ARCHIVE_BASE_PATH ??
  (GITHUB_REPO === `${GITHUB_ORG}.github.io` ? '/' : `/${GITHUB_REPO}`);
const ZENODO_DOI = process.env.ARCHIVE_ZENODO_DOI || '10.5281/zenodo.PENDING';

export const siteConfig = {
  githubOrg: GITHUB_ORG,
  githubRepo: GITHUB_REPO,
  repoUrl: `https://github.com/${GITHUB_ORG}/${GITHUB_REPO}`,
  siteUrl: SITE_URL,
  basePath: BASE_PATH,
  zenodoDoi: ZENODO_DOI,
  zenodoUrl: ZENODO_DOI.includes('PENDING')
    ? 'https://zenodo.org/'
    : `https://doi.org/${ZENODO_DOI}`,
  archiveVersion: 'V2-Clean (2026-12)',
  datasetUpdatedIso: '2026-12-22',
  metrics: {
    totalRecords: 155,
    coreRecords: 153,
    specialRecords: 2,
    internationalArchives: 14,
    hostedPublicDomainScans: 251,
    externalLinkOnlyRecords: 78,
    totalCatalogedAssets: 329,
    languages: 3,
  },
};

export function withBase(path) {
  const normalizedBase =
    siteConfig.basePath === '/'
      ? ''
      : siteConfig.basePath.replace(/\/+$/, '');
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  return `${normalizedBase}${normalizedPath}`;
}
