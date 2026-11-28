# KadaiOS navigation and settings

## Routes

| Route | Screen |
| --- | --- |
| `/` | Startup checks for the existing session and opens the appropriate screen. It is also the Home tab URL. |
| `/welcome` | Welcome, Get Started, Sign in, and Try Demo Shop. |
| `/language` | Six-language picker. It opens onboarding for new visitors and returns to Home or Settings when invoked from the workspace. |
| `/setup` and `/setup?mode=login` | Registration and sign-in, followed by shop details and preferences as needed. |
| `/setup?edit=profile` and `/setup?edit=preferences` | The same forms in edit mode for the signed-in owner. |
| `/billing`, `/speak`, `/inventory`, `/more` | The other four primary tabs. Speak shows the Phase 3 voice preview. |
| `/rescue` and `/tool/[feature]` | Planned business tools shared by Home and More. |
| `/settings` | Business profile and preferences, language, accessibility, voice status, connection and account controls. |
| `/help` and `/about` | Localized help and prototype information. |

The workspace tabs share the app's reusable navigation bar. It presents Home, Bills, Speak, Stock, and More in that order, uses turmeric yellow for Speak and highlights the current destination in Market Green. It's placed below the screen content and inside the side and bottom safe-area insets. Tabs keep their state and use tab history for Back. Settings, Help, About, and the planned tool routes opened from the workspace have their own back path. Unknown routes show an action that returns to the app.

## Sessions and demo navigation

Get Started opens the language picker and then the shared account form. A completed authenticated account opens Home from startup or sign-in. An incomplete account resumes shop details or preferences, according to what SQLite has saved. Splash, welcome, and onboarding use the root stack without the tab bar.

Expo Router gates workspace routes on a completed profile and preferences or an active demo session. During startup the app checks or restores the session before showing protected content. A guest who opens an edit link goes to sign-in. FastAPI checks account ownership for private profile, preference, inventory and dashboard requests.

Try Demo Shop opens Murugan Stores. Home and Settings can switch to Raja Stores or Lakshmi Mart and load their own records and default languages. Guests can choose another interface language independently. Exit Demo clears the saved demo selection and returns to Welcome. Sign out revokes the server session, clears the browser cookie or native stored session, and removes private workspace screens. When the logout request fails, the app reports the failure and allows retry.

## Settings and persistence

| Setting | Persistence and behavior |
| --- | --- |
| Shop profile | Existing profile form and FastAPI endpoints write the name, category, location and other shop details to SQLite. |
| Business preferences | Existing preferences form saves optional hours and collaboration to SQLite. Home refreshes when it regains focus. |
| Language | Tamil, English, Malayalam, Telugu, Kannada and Hindi use the same bundled translations. Selection updates the app and is saved on the device. For an account, the app also sends the preference to SQLite when the backend is reachable. |
| Larger text | The device preference increases built-in text sizes by 25%. Native font scaling remains enabled and the workspace adapts its layout using the combined scale. |
| Reduce animations | The device preference turns off stack fades and supported voice pulse effects. The app also respects the operating system's Reduce Motion preference. |
| Connection and version | Settings requests the FastAPI health endpoint when opened and when refreshed. It displays the result and the version declared in Expo app configuration. |

The two app accessibility preferences are stored locally alongside the device language preference. Changing them applies across the app and keeps them available after sign-out. The signed-in profile and business preferences belong to the account, while the accessibility options belong to the device.

## Prototype limits

Bills, Stock, Speak, and the future tools explain their planned workflows. Help contains static guidance. Advanced offline synchronization, phone calls and SMS are planned for later phases. Physical Android rendering, system font scaling, TalkBack, and Android hardware Back verification are scheduled for final testing.
