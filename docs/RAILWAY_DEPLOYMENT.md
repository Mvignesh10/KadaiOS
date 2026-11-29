# Deploy KadaiOS on Railway

Create two GitHub-backed services in the same Railway project and environment. Use the branch that contains these deployment changes after reviewing and publishing it.

| Setting | Backend | Frontend |
| --- | --- | --- |
| Service name | `backend` | `web` |
| Root Directory | `/backend` | `/mobile` |
| Builder | Dockerfile | Dockerfile |
| Dockerfile | `Dockerfile` in the service root | `Dockerfile` in the service root |
| Build and Start Command overrides | Leave blank | Leave blank |
| Service variable `PORT` | `8000` | `3000` |
| Healthcheck Path | `/health` | `/health` |
| Healthcheck Timeout | `300` seconds | `300` seconds |
| Public networking | Disabled | Generate a Railway domain targeting port `3000` |
| Storage | New volume mounted at `/app/data` | No volume required |
| Replicas | One | One |

Railway detects the service-local Dockerfiles. These settings go in Railway’s dashboard. Both services must be in the same environment for private DNS. [Railway monorepo deployment](https://docs.railway.com/deployments/monorepo) · [Railway private networking](https://docs.railway.com/networking/private-networking)

## Backend variables

```dotenv
PORT=8000
KADAIOS_DB_PATH=/app/data/kadaios.db
KADAIOS_PUBLIC_DEMO=1
```

Attach the new empty volume before the first deployment. Startup initializes SQLite and seeds the three fictional Phase 4 demo shops. Use a dedicated cloud volume and keep local SQLite databases and backups separate. Redeployments reuse the same volume. Keep any public domain or TCP proxy off the backend. [Railway volumes](https://docs.railway.com/volumes)

Same-origin requests work with modern browsers and need no CORS setting. To support a browser that sends an `Origin` without a Fetch Metadata header, set `KADAIOS_CORS_ORIGINS` to your exact web origin, such as `https://kadaios-web.up.railway.app`, with no trailing slash. Avoid wildcard origins.

## Frontend variables

```dotenv
PORT=3000
BACKEND_URL=http://backend.railway.internal:8000
```

Set `BACKEND_URL` on the running web service. Use an HTTP hostname and explicit port. The value must be an origin without a path or trailing slash. Keep `EXPO_PUBLIC_API_URL` unset on Railway. The frontend bundle sends requests to its own origin and Nginx proxies the original `/api/…` or `/health` request to the private backend. Railway terminates HTTPS at the generated `web` domain. [Railway domains](https://docs.railway.com/networking/domains/working-with-domains)

## Deploy and verify

1. Deploy `backend` with its volume and wait for a healthy deployment.
2. Deploy `web`, then generate its public domain. Visit `https://<web-domain>/health`. Verify `"status":"ok"`, `"public_demo":true`, and three demo shops.
3. Open the web root, choose **Try Demo Shop**, and verify Stock Warnings, Save Products, Smart Tips, and a typed assistant command. Reload a route such as `/stock-warnings` to check Expo Router fallback.
4. Confirm API and development endpoints such as `/docs`, `/openapi.json`, and `/api/auth/me` return 404. Use fictional details for all transactions. Demo shop records are shared across visitors to that shop.

Nginx substitutes only the configured origin and container DNS resolvers at startup. Request variables stay in the rendered configuration. DNS is consulted at request time and cached for five seconds, so backend startup and address changes require no web restart. The backend accepts both IPv4 and IPv6 where supported. Backend volume redeployments can briefly make proxied requests unavailable. Railway retries the health check during deployment, and later requests recover once the backend is reachable. [Railway healthchecks](https://docs.railway.com/deployments/healthchecks) · [Nginx proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

## Public demo and local development

- Public demo mode disables account and business profile routes, FastAPI documentation, and the legacy shared preferences write. It refuses to start with a database that already contains accounts or private shops. The public interface opens demo shops and omits credit customer names. Demo operations still enforce valid shop-scoped tokens and explicit business confirmations.
- Local development retains account sign-in and expiring sessions. Web sessions use HttpOnly, SameSite cookies, with Secure cookies for non-loopback hosts. Native sessions use the existing secure token storage. Owner queries remain scoped to the signed-in shop.
- Local startup remains `docker compose up` at `http://localhost:3000`. The container defaults to `http://backend:8000` when `BACKEND_URL` is unset. Expo Go can continue using the existing LAN backend URL in `mobile/.env.local`. OpenAI, Google and Sarvam API keys are unnecessary. The existing device speech provider rules still apply.

## Verification

- All 243 backend tests passed on Windows and in Docker. TypeScript, ESLint, all six locale catalogues, and the Web and Android bundle exports passed.
- Chrome verified same-origin local sign-in, cookie flags and logout. A direct API login also verified the native bearer-token flow.
- The isolated Railway-like stack used an IPv6-only private backend and no published backend port. The web app started before the backend and returned a proxied 502 until it became available. Nginx recovered after the backend received a new IPv6 address. The web container stayed running, and the fictional receipt, inventory balance, and demo token persisted.
- Chrome verified the public demo, API path and query handling, same-origin redirects, Expo Router deep-link reloads, and 404 responses for account and development routes. An invalid upstream URL failed validation. Both QA stacks used new SQLite volumes and started without a root `.env` file or AI credentials.

The Railway dashboard setup and public HTTPS endpoint still need verification after deployment. The existing local containers, volumes and other Docker projects were preserved.
