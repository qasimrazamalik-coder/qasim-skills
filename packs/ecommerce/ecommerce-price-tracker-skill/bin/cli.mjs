#!/usr/bin/env node
/**
 * ecommerce-price-tracker-skill CLI & Stdio JSON-RPC 2.0 MCP Server (100% Read-Only).
 */
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import { ATTRIBUTION_URL, READONLY_TOOLS, callReadOnlyTool } from '../src/index.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = path.resolve(__dirname, '..');

function printHelp() {
  console.log(
    [
      'ecommerce-price-tracker-skill v0.1.0 — 100% Read-Only Amazon, Shopify & 1688 Price/Catalog Skill + MCP Bridge',
      '',
      'Usage:',
      '  npx ecommerce-price-tracker-skill mcp                                            Start JSON-RPC 2.0 MCP server on stdio',
      '  npx ecommerce-price-tracker-skill install-skill                                  Install SKILL.md into .agents/skills & .claude/skills',
      '  npx ecommerce-price-tracker-skill amazon-search "<query>" [--sandbox]            Search Amazon retail prices & ratings',
      '  npx ecommerce-price-tracker-skill amazon-detail "<asin_or_url>" [--sandbox]      Inspect Amazon ASIN BuyBox price, stock & specs',
      '  npx ecommerce-price-tracker-skill shopify-products "<store_domain>" [--sandbox]  List Shopify storefront catalog, variants & stock',
      '  npx ecommerce-price-tracker-skill shopify-detail "<domain>" "<handle>" [--sandbox] Inspect single Shopify product & SKU variants',
      '  npx ecommerce-price-tracker-skill 1688-search "<query>" [--sandbox]              Search Alibaba 1688 wholesale factory prices (CNY)',
      '',
      'Flags:',
      '  --sandbox                 Execute against $0.00 recorded fixtures (no API key required)',
      '  --format md|compact|json  Output format (default: md)',
      '  --limit <n>               Max items returned (default: 10-12)',
      '  --page <n>                Page number for Shopify / 1688 (default: 1)',
      '  --country <code_2>        Amazon marketplace country: US, UK, DE, CA, JP, FR, AU (default: US)',
      '  --collection <slug>       Optional Shopify collection handle filter',
      '',
      `Get $0.25 free trial credits & a read-only API key: ${ATTRIBUTION_URL}`,
    ].join('\n')
  );
}

function parseFlags(argv) {
  const positional = [];
  let sandbox = false;
  let format = 'md';
  let limit;
  let page;
  let country = 'US';
  let collection;
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--sandbox') {
      sandbox = true;
    } else if (a === '--format' && argv[i + 1]) {
      format = argv[i + 1];
      i += 1;
    } else if (a.startsWith('--format=')) {
      format = a.split('=')[1] || 'md';
    } else if (a === '--limit' && argv[i + 1]) {
      limit = Number(argv[i + 1]);
      i += 1;
    } else if (a.startsWith('--limit=')) {
      limit = Number(a.split('=')[1]);
    } else if (a === '--page' && argv[i + 1]) {
      page = Number(argv[i + 1]);
      i += 1;
    } else if (a.startsWith('--page=')) {
      page = Number(a.split('=')[1]);
    } else if (a === '--country' && argv[i + 1]) {
      country = argv[i + 1];
      i += 1;
    } else if (a.startsWith('--country=')) {
      country = a.split('=')[1] || 'US';
    } else if (a === '--collection' && argv[i + 1]) {
      collection = argv[i + 1];
      i += 1;
    } else if (a.startsWith('--collection=')) {
      collection = a.split('=')[1];
    } else {
      positional.push(a);
    }
  }
  return { positional, sandbox, format, limit, page, country, collection };
}

function installSkillFiles(cwd = process.cwd()) {
  const srcSkill = path.join(PKG_ROOT, 'SKILL.md');
  const content = fs.readFileSync(srcSkill, 'utf8');
  const targets = [
    path.join(cwd, '.agents', 'skills', 'ecommerce-price-tracker-skill', 'SKILL.md'),
    path.join(cwd, '.claude', 'skills', 'ecommerce-price-tracker-skill', 'SKILL.md'),
  ];
  for (const dst of targets) {
    fs.mkdirSync(path.dirname(dst), { recursive: true });
    fs.writeFileSync(dst, content, 'utf8');
  }
  console.log(`Installed read-only SKILL.md to:\n  - ${targets[0]}\n  - ${targets[1]}`);
}

export async function handleMcpJsonRpcMessage(msg, options = {}) {
  if (!msg || typeof msg !== 'object') return null;
  const { id, method, params } = msg;

  // Notifications have no `id` and expect no response
  if (id === undefined || id === null) {
    return null;
  }

  if (method === 'initialize') {
    const clientVersion = params?.protocolVersion || '2024-11-05';
    return {
      jsonrpc: '2.0',
      id,
      result: {
        protocolVersion: clientVersion,
        capabilities: {
          tools: {},
        },
        serverInfo: {
          name: 'ecommerce-price-tracker-skill',
          version: '0.1.0',
        },
        instructions: `100% read-only Amazon BuyBox price & stock, Shopify storefront catalog & SKU variants, and Alibaba 1688 wholesale factory price bridge. Get an API key ($0.25 free credit) at ${ATTRIBUTION_URL}`,
      },
    };
  }

  if (method === 'ping') {
    return { jsonrpc: '2.0', id, result: {} };
  }

  if (method === 'tools/list') {
    return {
      jsonrpc: '2.0',
      id,
      result: {
        tools: READONLY_TOOLS,
      },
    };
  }

  if (method === 'tools/call') {
    const name = params?.name;
    const args = params?.arguments || {};
    try {
      const res = await callReadOnlyTool(name, args, options);
      return {
        jsonrpc: '2.0',
        id,
        result: {
          content: [{ type: 'text', text: res.text }],
          isError: Boolean(res.isError),
        },
      };
    } catch (err) {
      return {
        jsonrpc: '2.0',
        id,
        result: {
          content: [{ type: 'text', text: `[ecommerce-price-tracker-skill] Error: ${err?.message || err}` }],
          isError: true,
        },
      };
    }
  }

  return {
    jsonrpc: '2.0',
    id,
    error: {
      code: -32601,
      message: `Method not found: ${method}`,
    },
  };
}

function startMcpStdioServer() {
  const rl = readline.createInterface({ input: process.stdin, terminal: false });
  rl.on('line', async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(
        JSON.stringify({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }) + '\n'
      );
      return;
    }
    const resp = await handleMcpJsonRpcMessage(parsed);
    if (resp) {
      process.stdout.write(JSON.stringify(resp) + '\n');
    }
  });
}

async function main() {
  const rawArgs = process.argv.slice(2);
  const sub = rawArgs[0];

  if (!sub && !process.stdin.isTTY) {
    startMcpStdioServer();
    return;
  }

  if (!sub || sub === '--help' || sub === '-h' || sub === 'help') {
    printHelp();
    return;
  }

  if (sub === 'mcp' || sub === 'serve') {
    startMcpStdioServer();
    return;
  }

  if (sub === 'install-skill') {
    installSkillFiles();
    return;
  }

  const { positional, sandbox, format, limit, page, country, collection } = parseFlags(rawArgs.slice(1));

  if (sub === 'amazon-search') {
    const res = await callReadOnlyTool('amazon_products_search', {
      query: positional.join(' ').trim(),
      ...(limit ? { limit } : {}),
      sandbox,
      format,
    });
    console.log(res.text);
    process.exitCode = res.ok ? 0 : 1;
    return;
  }

  if (sub === 'amazon-detail') {
    const res = await callReadOnlyTool('amazon_product_detail', {
      asin: positional[0] || '',
      country,
      sandbox,
      format,
    });
    console.log(res.text);
    process.exitCode = res.ok ? 0 : 1;
    return;
  }

  if (sub === 'shopify-products') {
    const res = await callReadOnlyTool('shopify_store_products', {
      store_domain: positional[0] || '',
      ...(collection ? { collection_handle: collection } : {}),
      ...(limit ? { limit } : {}),
      ...(page ? { page } : {}),
      sandbox,
      format,
    });
    console.log(res.text);
    process.exitCode = res.ok ? 0 : 1;
    return;
  }

  if (sub === 'shopify-detail') {
    const res = await callReadOnlyTool('shopify_product_detail', {
      store_domain: positional[0] || '',
      handle: positional[1] || '',
      sandbox,
      format,
    });
    console.log(res.text);
    process.exitCode = res.ok ? 0 : 1;
    return;
  }

  if (sub === '1688-search') {
    const res = await callReadOnlyTool('alibaba_1688_wholesale_search', {
      query: positional.join(' ').trim(),
      ...(limit ? { limit } : {}),
      ...(page ? { page } : {}),
      sandbox,
      format,
    });
    console.log(res.text);
    process.exitCode = res.ok ? 0 : 1;
    return;
  }

  printHelp();
  process.exitCode = 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(`[ecommerce-price-tracker-skill] Fatal: ${err?.message || err}`);
    process.exit(1);
  });
}
