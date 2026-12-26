# Wix Platform Limitations

## Velo Sandbox Restrictions

### Runtime Environment

Velo backend code runs in a sandboxed Node.js-like environment managed by Wix. The sandbox enforces strict boundaries:

- **No filesystem access.** Functions like `fs.readFile()`, `fs.writeFile()`, and `path.resolve()` are unavailable. Store files in Wix Media Manager or external cloud storage (S3, GCS).
- **No child processes.** Spawning subprocesses or executing shell commands is blocked entirely. All processing must happen in the main execution thread.
- **No native modules.** npm packages that depend on native C/C++ addons (sharp, bcrypt, canvas) cannot be used. Use pure JavaScript alternatives (jimp for image processing, bcryptjs for hashing).
- **No WebSocket servers.** Velo does not support long-lived connections or WebSocket servers. Use HTTP functions for request-response patterns and Wix Realtime API for push notifications within the site.
- **No global state persistence.** Backend function invocations are stateless. Global variables are not shared between invocations. Use Wix Data collections or the Wix Secrets Manager for persistent state.

### Execution Time Limits

| Context | Maximum Execution Time |
|---------|----------------------|
| Backend web module function | 14 seconds |
| HTTP function | 14 seconds |
| Scheduled job | 14 seconds |
| Data hook (beforeInsert, etc.) | 5 seconds |
| Event handler | 14 seconds |
| Frontend page code | No hard limit (browser-bound) |

Functions that exceed the execution time limit are terminated. Long-running operations must be broken into smaller chunks. For bulk data processing, use pagination and process batches across multiple scheduled job invocations, persisting progress in a Wix Data collection.

### Restricted npm Packages

Velo allows importing a subset of npm packages, but many are unsupported:

**Blocked categories:**
- Packages requiring native binaries (sharp, canvas, bcrypt, node-sass).
- Packages that access the filesystem (fs-extra, glob, chokidar).
- Packages that spawn subprocesses (execa, cross-spawn).
- Packages that open network listeners (express, fastify, ws, socket.io).
- Packages with large bundle sizes exceeding the Velo size limit.

**Supported alternatives:**
- HTTP requests: `wix-fetch` (built-in) or `node-fetch` (pure JS).
- Encryption: `crypto-js` (pure JS crypto primitives).
- Date manipulation: `luxon`, `dayjs` (lightweight alternatives to moment.js).
- Data validation: `joi`, `yup`, `zod` (schema validation).
- UUID generation: `uuid` (pure JS).
- XML parsing: `fast-xml-parser` (pure JS).

Check package compatibility by attempting to import it in a Velo backend module. Incompatible packages throw an error at build time.

## API Rate Limits

### Wix REST API Limits

Wix enforces rate limits on API calls made by apps and Velo code:

| API Category | Rate Limit | Window |
|-------------|-----------|--------|
| Read operations (GET) | 100 requests | Per second per site |
| Write operations (POST/PUT/DELETE) | 50 requests | Per second per site |
| Bulk operations | 10 requests | Per second per site |
| Wix Data queries | 3000 requests | Per minute per site |
| HTTP functions (inbound) | Varies by plan | Per minute |

When rate limits are exceeded, the API returns HTTP 429 (Too Many Requests) with a `Retry-After` header. Implement exponential backoff starting at 1 second, doubling on each retry, with a maximum of 60 seconds.

### Bulk Operation Limits

Bulk APIs (batch insert, batch update, batch delete) have per-request item limits:

- `wixData.bulkInsert()` -- Maximum 1000 items per call.
- `wixData.bulkUpdate()` -- Maximum 1000 items per call.
- `wixData.bulkRemove()` -- Maximum 1000 items per call.
- Product bulk operations -- Maximum 100 products per call.
- Order bulk operations -- Maximum 100 orders per call.

For operations exceeding these limits, split the data into batches and process sequentially with a delay between batches (200-500ms) to avoid triggering rate limits.

### Webhook Delivery Limits

Wix delivers webhooks with the following constraints:

- Maximum 5 retry attempts for failed deliveries.
- Retry intervals: 30 seconds, 2 minutes, 10 minutes, 1 hour, 24 hours.
- Webhook endpoint must respond within 10 seconds. Slow endpoints cause delivery failures.
- Maximum payload size: 256 KB. Events with larger payloads include a reference ID for fetching the full data via API.

## Data Storage Limits

### Wix Data Collection Limits

| Constraint | Limit |
|-----------|-------|
| Maximum collections per site | 1000 |
| Maximum items per collection | 10,000,000 |
| Maximum fields per collection | 500 |
| Maximum text field size | 51,200 characters |
| Maximum rich text field size | 51,200 characters |
| Maximum image field | URL reference (no binary storage) |
| Maximum file field | URL reference (no binary storage) |
| Maximum query result size | 1000 items |
| Maximum `include()` depth | 1 level (no nested references) |

### Media Manager Limits

| Constraint | Limit |
|-----------|-------|
| Maximum file upload size | 25 MB |
| Maximum video upload size | 1 GB (paid plans) |
| Storage quota | Varies by plan (500 MB free, up to 50 GB Business Elite) |
| Concurrent uploads | 10 per site |

### Secrets Manager

| Constraint | Limit |
|-----------|-------|
| Maximum secrets per site | 50 |
| Maximum secret name length | 100 characters |
| Maximum secret value length | 4,096 characters |

Store API keys, webhook secrets, and external service credentials in the Wix Secrets Manager. Access secrets from backend code using `wix-secrets-backend`:

```javascript
import { getSecret } from 'wix-secrets-backend';

export async function getExternalApiKey() {
  const apiKey = await getSecret('EXTERNAL_API_KEY');
  return apiKey;
}
```

## Rendering and Performance Constraints

### No Server-Side Rendering Control

Wix manages all page rendering. Developers cannot:

- Control server-side rendering (SSR) behavior or hydration strategy.
- Set custom HTTP cache headers (Cache-Control, ETag, Expires) on pages.
- Configure CDN caching rules for static assets.
- Implement custom error pages (404, 500) beyond Wix's built-in options.
- Use server-side redirects outside of Wix's URL redirect manager.

### Frontend Performance Constraints

- Velo page code is bundled and served through Wix's CDN. Bundle size affects page load time.
- External scripts loaded via `$w.onReady()` or HTML embeds are not optimized by Wix's bundler.
- Dynamic pages (pages driven by Wix Data collections) have additional latency due to data fetching at render time.
- Custom fonts loaded via code injection add to page weight. Use Wix's built-in font library when possible.

### Widget Rendering

Site widgets rendered by CLI apps are loaded inside iframes. This introduces:

- Iframe communication overhead (postMessage for parent-child communication).
- Separate CSS context (widget styles do not inherit from the parent page).
- Additional network requests for widget assets.
- Potential layout shift as the widget iframe loads and resizes.

Minimize widget bundle size and use lazy loading for non-critical widget content to reduce impact on page load performance.

## CLI App Limitations

### Development Environment

- The `wix dev` command requires a tunnel to Wix servers. Corporate firewalls or VPNs may block tunnel connections.
- Hot reload works for dashboard pages but may require manual refresh for backend extensions and event handlers.
- Local testing of webhooks requires the tunnel to be active. Webhooks cannot be tested offline.

### Deployment

- CLI apps are deployed through the Wix Developers Center, not through custom CI/CD pipelines to Wix infrastructure.
- Backend extensions (event handlers, SPIs) run on Wix's serverless platform. There is no control over the runtime version, memory allocation, or region selection.
- Dashboard pages and widgets are bundled and served from Wix's CDN. There is no option to self-host these assets.

### External Infrastructure

- CLI apps that require custom backend logic (databases, queues, ML inference) must host that infrastructure externally and communicate with Wix through REST APIs and webhooks.
- Wix does not provide database, cache, or queue services to CLI apps beyond Wix Data collections.
- Cross-origin requests from dashboard pages to external backends require proper CORS configuration.
