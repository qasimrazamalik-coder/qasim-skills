/**
 * ecommerce-price-tracker-skill — 100% Strictly Read-Only E-Commerce Price, Stock & Catalog Bridge.
 * Covers Amazon product search & ASIN BuyBox detail, Shopify storefront catalog & variant detail,
 * and Alibaba 1688 factory wholesale price benchmarking. ZERO cart, checkout, order, or write operations exist.
 */

export const ATTRIBUTION_URL =
  'https://agentapigate.ai/?utm_source=npm_skill&utm_medium=readme&utm_campaign=skills_matrix_ecommerce-price-tracker-skill';

export const DEFAULT_API_BASE_URL = 'https://api.agentapigate.ai';

const ALLOWED_AMAZON_COUNTRIES = new Set(['US', 'UK', 'GB', 'DE', 'CA', 'JP', 'FR', 'AU']);

export const READONLY_TOOLS = Object.freeze([
  {
    name: 'amazon_products_search',
    description:
      'Read-only Amazon product search returning live retail prices, currency, star ratings, review counts, and product URLs ($0.0030/call, $0 on empty/error, or $0 with sandbox=true).',
    annotations: {
      title: 'Amazon Product Price & Rating Search (Read-Only)',
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
    inputSchema: {
      type: 'object',
      properties: {
        query: {
          type: 'string',
          description: 'Retail product search keyword (e.g. "mechanical keyboard wireless").',
        },
        limit: {
          type: 'integer',
          minimum: 1,
          maximum: 20,
          default: 10,
          description: 'Maximum matching listings to return (1-20).',
        },
        format: {
          type: 'string',
          enum: ['md', 'compact', 'json'],
          default: 'md',
          description: 'Output format ("md" or "compact" saves 60-85% LLM context tokens).',
        },
        sandbox: {
          type: 'boolean',
          default: false,
          description: 'Set true for a $0.00 keyless recorded fixture response.',
        },
      },
      required: ['query'],
      additionalProperties: false,
    },
  },
  {
    name: 'amazon_product_detail',
    description:
      'Read-only Amazon ASIN product inspector returning BuyBox price, currency, stock availability, star rating, review count, category path, and technical specs ($0.0030/call, $0 on empty/error, or $0 with sandbox=true).',
    annotations: {
      title: 'Amazon ASIN BuyBox Price, Stock & Specs Detail (Read-Only)',
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
    inputSchema: {
      type: 'object',
      properties: {
        asin: {
          type: 'string',
          description:
            '10-character Amazon ASIN (e.g. "B0BDHWDR12") or public Amazon product URL (/dp/ASIN).',
        },
        country: {
          type: 'string',
          enum: ['US', 'UK', 'GB', 'DE', 'CA', 'JP', 'FR', 'AU'],
          default: 'US',
          description: 'Amazon marketplace country code (default "US").',
        },
        format: {
          type: 'string',
          enum: ['md', 'compact', 'json'],
          default: 'md',
          description: 'Output format ("md" recommended for LLM agents).',
        },
        sandbox: {
          type: 'boolean',
          default: false,
          description: 'Set true for a $0.00 keyless recorded fixture response.',
        },
      },
      required: ['asin'],
      additionalProperties: false,
    },
  },
  {
    name: 'shopify_store_products',
    description:
      'Read-only Shopify storefront catalog monitor returning paginated products, SKU variants, live prices, compare-at discounts, and stock availability ($0.0010/call, $0 on empty/error, or $0 with sandbox=true).',
    annotations: {
      title: 'Shopify Storefront Product Catalog & Stock Feed (Read-Only)',
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
    inputSchema: {
      type: 'object',
      properties: {
        store_domain: {
          type: 'string',
          description: 'Public Shopify store domain (e.g. "allbirds.com", "gymshark.com").',
        },
        collection_handle: {
          type: 'string',
          description: 'Optional collection slug to filter products by collection.',
        },
        limit: {
          type: 'integer',
          minimum: 1,
          maximum: 50,
          default: 10,
          description: 'Products per page (1-50).',
        },
        page: {
          type: 'integer',
          minimum: 1,
          maximum: 100,
          default: 1,
          description: 'Page number (>= 1).',
        },
        format: {
          type: 'string',
          enum: ['md', 'compact', 'json'],
          default: 'md',
          description: 'Output format ("md" or "compact" recommended).',
        },
        sandbox: {
          type: 'boolean',
          default: false,
          description: 'Set true for a $0.00 keyless recorded fixture response.',
        },
      },
      required: ['store_domain'],
      additionalProperties: false,
    },
  },
  {
    name: 'shopify_product_detail',
    description:
      'Read-only Shopify single-product inspector returning option matrices, variant SKUs, live variant pricing, compare-at price, weights, and stock status ($0.0010/call, $0 on empty/error, or $0 with sandbox=true).',
    annotations: {
      title: 'Shopify Single Product & Variant Price Detail (Read-Only)',
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
    inputSchema: {
      type: 'object',
      properties: {
        store_domain: {
          type: 'string',
          description: 'Public Shopify store domain (e.g. "allbirds.com").',
        },
        handle: {
          type: 'string',
          description:
            'Product handle slug (e.g. "mens-varsity-jersey-light-grey-verdant-green") or public /products/<handle> URL.',
        },
        format: {
          type: 'string',
          enum: ['md', 'compact', 'json'],
          default: 'md',
          description: 'Output format ("md" returns token-efficient Markdown).',
        },
        sandbox: {
          type: 'boolean',
          default: false,
          description: 'Set true for a $0.00 keyless recorded fixture response.',
        },
      },
      required: ['store_domain', 'handle'],
      additionalProperties: false,
    },
  },
  {
    name: 'alibaba_1688_wholesale_search',
    description:
      'Read-only Alibaba 1688 factory wholesale search returning B2B unit prices in CNY, English translated titles, sales volume, and supplier offer URLs ($0.0030/call, $0 on empty/error, or $0 with sandbox=true).',
    annotations: {
      title: 'Alibaba 1688 Factory Wholesale Price Search (Read-Only)',
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
    inputSchema: {
      type: 'object',
      properties: {
        query: {
          type: 'string',
          description: 'Wholesale sourcing keyword in English or Chinese (e.g. "wireless charger magnetic").',
        },
        limit: {
          type: 'integer',
          minimum: 1,
          maximum: 20,
          default: 12,
          description: 'Maximum wholesale offers returned (1-20).',
        },
        page: {
          type: 'integer',
          minimum: 1,
          maximum: 50,
          default: 1,
          description: 'Results page number (>= 1).',
        },
        format: {
          type: 'string',
          enum: ['md', 'compact', 'json'],
          default: 'md',
          description: 'Output format ("md" or "compact" recommended).',
        },
        sandbox: {
          type: 'boolean',
          default: false,
          description: 'Set true for a $0.00 keyless recorded fixture response.',
        },
      },
      required: ['query'],
      additionalProperties: false,
    },
  },
]);

const TOOL_ROUTE_MAP = Object.freeze({
  amazon_products_search: '/v1/amazon/products/search',
  amazon_product_detail: '/v1/amazon/product/detail',
  shopify_store_products: '/v1/commerce/shopify/products',
  shopify_product_detail: '/v1/commerce/shopify/product_detail',
  alibaba_1688_wholesale_search: '/v1/commerce/alibaba_1688/search',
});

export function buildAuthGuidanceMessage(statusOrReason = 'MISSING_API_KEY') {
  return [
    `[ecommerce-price-tracker-skill] Authentication or balance required (${statusOrReason}).`,
    `1) Claim $0.25 free trial credits & a read-only aag_agent_* API key ($0/mo PAYG) at:`,
    `   ${ATTRIBUTION_URL}`,
    `2) Export your key: export AGENTAPIGATE_API_KEY="aag_agent_..."`,
    `3) Or pass sandbox=true (--sandbox) to test with $0.00 recorded fixtures right now.`,
  ].join('\n');
}

export function resolveApiKey(env = process.env) {
  return (env.AGENTAPIGATE_API_KEY || env.AAG_API_KEY || '').trim();
}

function isPrivateOrReservedHost(rawHost) {
  const host = String(rawHost || '')
    .trim()
    .toLowerCase()
    .replace(/^\[|\]$/g, '')
    .replace(/\.$/, '');
  if (!host) return true;
  if (
    host === 'localhost' ||
    host === '0.0.0.0' ||
    host === '::1' ||
    host === '::' ||
    host.endsWith('.localhost') ||
    host.endsWith('.local') ||
    host.endsWith('.internal') ||
    host.endsWith('.home.arpa')
  ) {
    return true;
  }

  // Block all IPv4 literals (private RFC1918, loopback, link-local 169.254/16, CGNAT 100.64/10, and raw IP hosts)
  if (/^\d+\.\d+\.\d+\.\d+$/.test(host)) {
    return true;
  }

  // Block all IPv6 literals
  if (host.includes(':')) {
    return true;
  }

  if (!host.includes('.') || !/^[a-z0-9.-]+$/.test(host)) {
    return true;
  }
  return false;
}

export function assertSafePublicStoreDomain(rawInput) {
  const trimmed = String(rawInput || '').trim();
  if (!trimmed) {
    throw new Error('Missing required public store_domain.');
  }
  let candidateUrl = trimmed;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) {
    let parsedScheme;
    try {
      parsedScheme = new URL(trimmed);
    } catch {
      throw new Error('Invalid store URL or domain.');
    }
    if (parsedScheme.protocol !== 'http:' && parsedScheme.protocol !== 'https:') {
      throw new Error('Unsupported URL scheme: only public http:// or https:// store domains are allowed.');
    }
    candidateUrl = trimmed;
  } else {
    candidateUrl = `https://${trimmed}`;
  }

  let parsed;
  try {
    parsed = new URL(candidateUrl);
  } catch {
    throw new Error('Invalid store domain: expected a public registered domain such as "allbirds.com".');
  }

  if (parsed.username || parsed.password || parsed.port) {
    throw new Error('Blocked non-standard domain authority (credentials or custom port not permitted).');
  }

  const host = parsed.hostname.toLowerCase().replace(/^www\./, '');
  if (isPrivateOrReservedHost(parsed.hostname) || isPrivateOrReservedHost(host)) {
    throw new Error('Blocked local/private hostname: only public storefront domains are permitted.');
  }
  return host;
}

export function normalizeAmazonAsin(rawAsinOrUrl) {
  const trimmed = String(rawAsinOrUrl || '').trim();
  if (!trimmed) {
    throw new Error('Missing required Amazon "asin" (10-character ASIN or public Amazon /dp/ URL).');
  }
  if (/^[A-Za-z0-9]{10}$/.test(trimmed)) {
    return trimmed.toUpperCase();
  }
  if (/^https?:\/\//i.test(trimmed)) {
    const match = trimmed.match(/\/(?:dp|gp\/product)\/([A-Za-z0-9]{10})(?:[/?#]|$)/i);
    if (match?.[1]) {
      return match[1].toUpperCase();
    }
  }
  throw new Error(
    'Invalid Amazon "asin": expected a 10-character alphanumeric ASIN (e.g. "B0BDHWDR12") or Amazon /dp/<ASIN> URL.'
  );
}

export function normalizeShopifyHandle(rawHandleOrUrl) {
  const trimmed = String(rawHandleOrUrl || '').trim();
  if (!trimmed) {
    throw new Error('Missing required Shopify product "handle".');
  }
  let candidate = trimmed;
  if (/^https?:\/\//i.test(trimmed)) {
    let parsed;
    try {
      parsed = new URL(trimmed);
    } catch {
      throw new Error('Invalid Shopify product URL.');
    }
    if (isPrivateOrReservedHost(parsed.hostname)) {
      throw new Error('Blocked local/private hostname in Shopify product URL.');
    }
    const prodMatch = parsed.pathname.match(/\/products\/([a-zA-Z0-9._-]+)(?:\/|$)/);
    if (!prodMatch?.[1]) {
      throw new Error('Shopify product URL must contain /products/<handle>.');
    }
    candidate = prodMatch[1];
  } else {
    candidate = candidate.replace(/^\/?products\//i, '').replace(/\/+$/, '');
  }

  if (!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,160}$/.test(candidate)) {
    throw new Error(
      'Invalid Shopify product "handle": expected a URL slug such as "mens-varsity-jersey-light-grey-verdant-green".'
    );
  }
  return candidate;
}

export async function callReadOnlyTool(toolName, args = {}, options = {}) {
  const routePath = TOOL_ROUTE_MAP[toolName];
  if (!routePath) {
    throw new Error(
      `Unknown read-only tool "${toolName}". Allowed read-only tools: ${Object.keys(TOOL_ROUTE_MAP).join(', ')}`
    );
  }

  // Validate inputs (including local SSRF & ASIN/handle checks) BEFORE network dispatch, even in sandbox mode!
  const queryParams = new URLSearchParams();
  if (toolName === 'amazon_products_search') {
    const query = String(args.query || '').trim();
    if (query.length < 2) {
      throw new Error('Missing required "query" (at least 2 characters) for amazon_products_search.');
    }
    queryParams.set('query', query);
    if (args.limit !== undefined && args.limit !== null) {
      const lim = Math.min(20, Math.max(1, Number(args.limit) || 10));
      queryParams.set('limit', String(lim));
    }
  } else if (toolName === 'amazon_product_detail') {
    const cleanAsin = normalizeAmazonAsin(args.asin);
    queryParams.set('asin', cleanAsin);
    if (args.country !== undefined && args.country !== null && String(args.country).trim()) {
      const cc = String(args.country).trim().toUpperCase();
      if (!ALLOWED_AMAZON_COUNTRIES.has(cc)) {
        throw new Error(`Unsupported Amazon country "${cc}". Allowed: US, UK, GB, DE, CA, JP, FR, AU.`);
      }
      queryParams.set('country', cc);
    }
  } else if (toolName === 'shopify_store_products') {
    const safeDomain = assertSafePublicStoreDomain(args.store_domain);
    queryParams.set('store_domain', safeDomain);
    if (args.collection_handle !== undefined && args.collection_handle !== null && String(args.collection_handle).trim()) {
      const col = String(args.collection_handle).trim();
      if (!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,120}$/.test(col)) {
        throw new Error('Invalid "collection_handle": expected an alphanumeric collection slug.');
      }
      queryParams.set('collection_handle', col);
    }
    if (args.limit !== undefined && args.limit !== null) {
      const lim = Math.min(50, Math.max(1, Number(args.limit) || 10));
      queryParams.set('limit', String(lim));
    }
    if (args.page !== undefined && args.page !== null) {
      const pg = Math.min(100, Math.max(1, Number(args.page) || 1));
      queryParams.set('page', String(pg));
    }
  } else if (toolName === 'shopify_product_detail') {
    const safeDomain = assertSafePublicStoreDomain(args.store_domain);
    const safeHandle = normalizeShopifyHandle(args.handle);
    queryParams.set('store_domain', safeDomain);
    queryParams.set('handle', safeHandle);
  } else if (toolName === 'alibaba_1688_wholesale_search') {
    const query = String(args.query || '').trim();
    if (query.length < 2) {
      throw new Error('Missing required "query" (at least 2 characters) for alibaba_1688_wholesale_search.');
    }
    queryParams.set('query', query);
    if (args.limit !== undefined && args.limit !== null) {
      const lim = Math.min(20, Math.max(1, Number(args.limit) || 12));
      queryParams.set('limit', String(lim));
    }
    if (args.page !== undefined && args.page !== null) {
      const pg = Math.min(50, Math.max(1, Number(args.page) || 1));
      queryParams.set('page', String(pg));
    }
  }

  const sandbox = Boolean(args.sandbox);
  const apiKey = options.apiKey !== undefined ? String(options.apiKey).trim() : resolveApiKey(options.env);
  if (!sandbox && !apiKey) {
    return {
      ok: false,
      isError: true,
      status: 401,
      text: buildAuthGuidanceMessage('MISSING_AGENTAPIGATE_API_KEY'),
    };
  }

  const format = ['md', 'compact', 'json'].includes(String(args.format || ''))
    ? String(args.format)
    : 'md';

  const baseUrl = String(options.baseUrl || process.env.AGENTAPIGATE_BASE_URL || DEFAULT_API_BASE_URL).replace(
    /\/+$/,
    ''
  );
  const url = new URL(`${baseUrl}${routePath}`);
  queryParams.forEach((val, key) => url.searchParams.set(key, val));
  url.searchParams.set('format', format);

  const headers = {
    Accept: 'application/json, text/markdown, text/plain;q=0.9',
    'User-Agent': 'ecommerce-price-tracker-skill/0.1.0 (read-only)',
  };
  if (sandbox) {
    headers['X-Sandbox'] = '1';
  } else if (apiKey) {
    headers.Authorization = `Bearer ${apiKey}`;
  }

  const fetchImpl = options.fetchImpl || globalThis.fetch;
  const res = await fetchImpl(url.toString(), {
    method: 'GET', // Hardcoded HTTP GET — strictly read-only
    headers,
  });

  const rawBody = await res.text();
  if (res.status === 401 || res.status === 402) {
    return {
      ok: false,
      isError: true,
      status: res.status,
      text: `${buildAuthGuidanceMessage(`HTTP_${res.status}`)}\n\nGateway response: ${rawBody.slice(0, 600)}`,
    };
  }

  if (!res.ok) {
    return {
      ok: false,
      isError: true,
      status: res.status,
      text: `[ecommerce-price-tracker-skill] Upstream HTTP ${res.status} ($0.00 charged on errors): ${rawBody.slice(0, 1200)}`,
    };
  }

  const costUsd = res.headers.get('x-aag-cost-usd') || '0.000000';
  const tokensEst = res.headers.get('x-aag-tokens-est') || '';
  let formatted = rawBody;
  try {
    const parsed = JSON.parse(rawBody);
    if (typeof parsed?.markdown === 'string') {
      formatted = parsed.markdown;
    } else if (typeof parsed?.data === 'string') {
      formatted = parsed.data;
    } else if (typeof parsed?.data?.markdown === 'string') {
      formatted = parsed.data.markdown;
    } else {
      formatted = JSON.stringify(parsed, null, 2);
    }
  } catch {}

  const receiptFooter = `\n\n---\nReceipt: cost_usd=$${costUsd}${tokensEst ? ` · tokens_est=${tokensEst}` : ''}${sandbox ? ' · mode=sandbox($0)' : ''}`;
  return {
    ok: true,
    isError: false,
    status: res.status,
    costUsd,
    tokensEst,
    text: `${formatted}${receiptFooter}`,
  };
}
