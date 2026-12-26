# Stage 4: Preview and approval

Ask once: **local server or a Vercel link?**

## Local
`npx serve mockup` (or `python -m http.server 4173` inside the folder). Give the URL. Stop the server you started when finished.

## Vercel
1. No account: the user creates one at vercel.com. You do not create accounts or type passwords. Note: the free Hobby plan is for non-commercial use, so client work may need a paid plan.
2. Connect with `npx vercel login`, or a token the user creates (Account Settings, Tokens) exported as the `VERCEL_TOKEN` environment variable. The CLI does not read `.env` by itself, and `--token` on the command line can leak into logs.
3. Check for `mockup/.vercel/project.json` before creating a new project.
4. Confirm with the user that anyone with the link can see it.
5. If the mockup holds client data, first add `mockup/vercel.json` so search engines skip it (this does **not** make it private):
   `{"headers":[{"source":"/(.*)","headers":[{"key":"X-Robots-Tag","value":"noindex"}]}]}`
6. `npx vercel deploy mockup --prod --yes`
7. Open the URL once and verify before sharing it.

## Feedback loop
Record every comment as a numbered list, fix all, redeploy, report per number.

**Gate:** "Mockup approved. Shall we start the Shopify theme?" Wait for yes.
