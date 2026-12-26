# Flutter Package Catalog — Quick Reference

Common Flutter packages organized by category with brief descriptions and what their
presence signals about the project.

## State Management

| Package | Signal |
|---------|--------|
| `provider` | Standard ChangeNotifier-based state. Simple, official recommendation for beginners. |
| `flutter_bloc` | Event-driven architecture. Team values testability and clear data flow. |
| `bloc` | Core BLoC library (flutter_bloc includes this). |
| `riverpod` / `flutter_riverpod` | Modern, compile-safe state. Team is up-to-date with ecosystem trends. |
| `hooks_riverpod` | Riverpod + flutter_hooks for cleaner widget lifecycle. |
| `riverpod_annotation` | Code-gen Riverpod. Newer, more concise syntax. |
| `get` / `getx` | All-in-one (state + routing + DI). Popular in Indian/Asian dev community. |
| `mobx` / `flutter_mobx` | Observable-based (like MobX in JS). Less common in Flutter. |
| `redux` / `flutter_redux` | Predictable state container. Rare in Flutter, usually JS devs. |
| `stacked` | MVVM architecture package. Was `provider_architecture`. Opinionated. |
| `signals` | Dart signals (reactive primitives). Very new, performance-focused. |

## Navigation & Routing

| Package | Signal |
|---------|--------|
| `go_router` | Official Flutter team router. Declarative, supports deep linking. |
| `auto_route` | Code-gen router. Type-safe, less boilerplate than manual routes. |
| `get` (routing) | GetX routing. `Get.to()`, `Get.toNamed()`. Often paired with GetX state. |
| `beamer` | Declarative router using Navigator 2.0. Less common. |
| `routemaster` | Page-based router. Simple API. |
| `fluro` | Older router, still in some legacy projects. |

## Networking

| Package | Signal |
|---------|--------|
| `http` | Basic HTTP client. Simple projects or one-off calls. |
| `dio` | Advanced HTTP client. Interceptors, form data, cancellation. De facto standard. |
| `retrofit` | Type-safe HTTP client (code-gen on top of dio). Clean API approach. |
| `chopper` | Another code-gen HTTP client. Less common than retrofit. |
| `graphql_flutter` | GraphQL. Different API paradigm entirely. |
| `web_socket_channel` | Raw WebSocket. Real-time data. |
| `socket_io_client` | Socket.IO client. Server uses Socket.IO (Node.js common). |

## Firebase

| Package | Signal |
|---------|--------|
| `firebase_core` | Required base. If present, project uses Firebase. |
| `firebase_auth` | Phone/email/social auth via Firebase. |
| `cloud_firestore` | NoSQL document database. Real-time sync capable. |
| `firebase_database` | Realtime Database (older, simpler than Firestore). |
| `firebase_messaging` | Push notifications (FCM). |
| `firebase_storage` | File/image storage. |
| `firebase_analytics` | Usage analytics. |
| `firebase_crashlytics` | Crash reporting. |
| `firebase_remote_config` | Feature flags and remote configuration. |
| `firebase_dynamic_links` | Deep links (deprecated, moving to App Links). |

## Local Storage

| Package | Signal |
|---------|--------|
| `shared_preferences` | Simple key-value storage. Settings, tokens, flags. |
| `hive` / `hive_flutter` | Fast NoSQL. Offline-first apps, caching. |
| `sqflite` | SQLite. Relational data, complex queries. |
| `isar` | Fast NoSQL (by hive author). Modern, performant. |
| `drift` (was `moor`) | Type-safe SQLite wrapper with code gen. |
| `objectbox` | High-performance NoSQL. |
| `path_provider` | Get device storage paths. Almost always present. |
| `flutter_secure_storage` | Encrypted storage. Tokens, sensitive data. |

## UI & Design

| Package | Signal |
|---------|--------|
| `sizer` | Responsive sizing (.sp, .w, .h). Common in Indian market apps. |
| `flutter_screenutil` | Another responsive sizing approach. |
| `cached_network_image` | Image loading with cache. Standard for any image-heavy app. |
| `shimmer` | Skeleton loading effect. Good UX practice. |
| `lottie` | After Effects animations. Polished UI. |
| `flutter_svg` | SVG rendering. Vector icons/illustrations. |
| `google_fonts` | Google Fonts at runtime. |
| `animations` | Material motion animations. Official package. |
| `flutter_staggered_grid_view` | Pinterest-style grids. |
| `pull_to_refresh` / `easy_refresh` | Pull-to-refresh lists. |

## Media

| Package | Signal |
|---------|--------|
| `image_picker` | Camera/gallery image selection. |
| `camera` | Direct camera access. Custom camera UI. |
| `video_player` | Video playback. |
| `agora_rtc_engine` | Real-time audio/video calls (Agora). Social/calling apps. |
| `agora_rtm` | Real-time messaging/signaling (Agora). |
| `audioplayers` | Audio playback. |
| `just_audio` | Advanced audio playback. |
| `flutter_sound` | Audio recording. |
| `photo_view` | Zoomable images. Gallery feature. |

## Payments

| Package | Signal |
|---------|--------|
| `razorpay_flutter` | Razorpay payments. Indian market app. |
| `flutter_stripe` | Stripe payments. Global/Western market. |
| `in_app_purchase` | App Store / Play Store purchases. |
| `pay` | Google Pay / Apple Pay. |

## Auth

| Package | Signal |
|---------|--------|
| `firebase_auth` | Firebase Authentication. |
| `google_sign_in` | Google OAuth login. |
| `flutter_facebook_auth` | Facebook login. |
| `sign_in_with_apple` | Apple login (required for iOS with social login). |
| `local_auth` | Biometrics (fingerprint, face). |
| `flutter_appauth` | Generic OAuth 2.0 / OpenID Connect. |

## Code Generation & Serialization

| Package | Signal |
|---------|--------|
| `json_annotation` + `json_serializable` | Type-safe JSON parsing. Standard approach. |
| `freezed` + `freezed_annotation` | Immutable data classes + unions. Modern Dart. |
| `build_runner` | Code gen runner. Required by json_serializable, freezed, etc. |
| `equatable` | Value equality without boilerplate. Common with BLoC. |
| `copy_with_extension` | copyWith for data classes. |

## Platform Integration

| Package | Signal |
|---------|--------|
| `url_launcher` | Open URLs, emails, phone. Almost universal. |
| `share_plus` | Native share sheet. |
| `permission_handler` | Request runtime permissions. |
| `connectivity_plus` | Network connectivity monitoring. |
| `device_info_plus` | Device information. |
| `package_info_plus` | App version info. |
| `flutter_local_notifications` | Local notifications. |
| `flutter_callkit_incoming` | iOS CallKit + Android call UI. VoIP apps. |

## Testing (dev_dependencies)

| Package | Signal |
|---------|--------|
| `flutter_test` | Default test framework. |
| `mockito` | Mocking for unit tests. |
| `bloc_test` | BLoC-specific testing utilities. |
| `integration_test` | End-to-end testing. |
| `golden_toolkit` | Screenshot/golden testing. |
| `mocktail` | Modern mocking (no code gen needed). |

## OTA & Distribution

| Package | Signal |
|---------|--------|
| `shorebird` (in shorebird.yaml) | Code push / OTA updates. |
| `firebase_app_distribution` | Beta distribution. |
