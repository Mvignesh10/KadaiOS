# Account and shop onboarding

## Getting started

Start the existing stack with `docker compose up` and open [the evaluation preview](http://localhost:3000). **Try Demo Shop** opens the seeded, simulated shops without an account. **Get Started** opens language selection, followed by three onboarding stages.

1. **Account.** Create an account with an owner name, Indian mobile number, and password, or sign in with a mobile number and password.
2. **Shop details.** The owner name is prefilled. Enter a shop name, category, town or village, and preferred language. Choosing **Other small business** opens a custom category field.
3. **Preferences.** Keep or change the selected language. Opening and closing times are optional and use 24-hour `HH:MM` format. The nearby-shop collaboration flag starts off and stores interest for future use.

The back button keeps the draft while moving between shop details and preferences. The shop details are saved before the preferences step, so signing in again resumes an incomplete profile. Confirmation appears after the server has saved the profile and preferences. **Open My Shop** opens the existing dashboard. A valid returning session with both records goes straight to the dashboard. Settings offers profile editing, preference editing, language changes, and sign-out.

## Authentication and data access

The API normalizes Indian mobile numbers to `+91` format and SQLite enforces uniqueness. Passwords use salted Argon2id hashing through `argon2-cffi`. Sessions expire after seven days. The server stores a SHA-256 digest of each cryptographically random token, and signing out revokes the presented session.

The same-origin Web preview uses an HttpOnly, SameSite=Strict cookie scoped to `/api`. Cookies require Secure transport outside loopback. Use HTTPS for a remote preview that handles real credentials. Native Expo stores bearer tokens in SecureStore. Browser responses omit the bearer token, and validation responses omit submitted credential fields.

| API | Behavior |
| --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login` | Start a session. Registration returns a conflict for an existing mobile number. |
| `GET /api/auth/me`, `POST /api/auth/logout` | Restore the active account and onboarding stage, or revoke the current session. |
| `POST, GET, PUT /api/business/profile` | Create, read, and update the signed-in user’s shop. |
| `GET, PUT, PATCH /api/business/preferences` | Read or save the user’s preferences. PATCH updates only the preferred language. |

Shop, dashboard, and product lookups enforce ownership on private shops. The legacy shop creation endpoint also requires authentication. Demo lists and legacy demo preferences are scoped to seeded shops. The app selects a demo shop locally and sends its public dashboard requests without account credentials. Registered dashboards show their own shop and its available data.

## SQLite records

| Table | Purpose |
| --- | --- |
| `users` | Owner name, unique normalized mobile number, password hash, and creation time. |
| `sessions` | Token digest, user, expiry, and revocation timestamp. |
| `shops` and `business_profiles` | Existing shop fields plus a unique owner-to-shop relationship and profile update timestamp. Existing dashboard foreign keys stay valid. |
| `business_preferences` | Per-shop language, optional hours, and the collaboration flag. Future voice or recommendation settings can be added to this owned record. |

Startup adds the tables to the existing SQLite volume. Existing demo rows remain usable. Historical prototype shop rows without a verified owner association are retained in SQLite and excluded from public and account routes.

## Prototype limits

Mobile-number ownership verification and advanced account recovery are deferred to the finale. Accounts are limited to one shop. The collaboration preference saves a private flag only. The six onboarding translations are bundled, with native-speaker review pending for the five regional languages. Physical Android rendering, system font scaling, and TalkBack remain pending for the final testing phase.
