# Flutter Architecture Patterns — Detection Guide

## Table of Contents
1. [Provider + Services](#provider--services)
2. [BLoC / Cubit](#bloc--cubit)
3. [Riverpod](#riverpod)
4. [GetX](#getx)
5. [Clean Architecture](#clean-architecture)
6. [MVVM](#mvvm)
7. [Feature-First](#feature-first)
8. [Hybrid Patterns](#hybrid-patterns)

---

## Provider + Services

**Prevalence:** Very common in Indian market apps and small-to-medium projects.

**Folder structure:**
```
lib/
├── providers/        # ChangeNotifier classes
├── services/         # Business logic, API calls
├── screens/          # UI
├── components/       # Reusable widgets
└── models/           # Data classes (sometimes absent — raw Maps used)
```

**Code signatures:**
```dart
// Provider class
class UserProvider extends ChangeNotifier {
  User? _user;
  User? get user => _user;
  
  Future<void> fetchUser() async {
    _user = await UserService.getUser();
    notifyListeners();
  }
}

// UI consumption
Consumer<UserProvider>(
  builder: (context, provider, child) => Text(provider.user?.name ?? ''),
)

// Or context extensions
final user = context.watch<UserProvider>().user;
```

**Characteristics:**
- Simple, low boilerplate
- State and logic often co-located in provider
- Services may be static methods or singletons
- Scales to ~30 providers before becoming unwieldy
- Often paired with `MultiProvider` in `main.dart`

---

## BLoC / Cubit

**Prevalence:** Enterprise apps, teams that value testability and separation.

**Folder structure:**
```
lib/
├── blocs/ (or cubits/)
│   ├── auth/
│   │   ├── auth_bloc.dart
│   │   ├── auth_event.dart
│   │   └── auth_state.dart
├── repositories/
├── models/
├── screens/ (or pages/)
└── widgets/
```

**Code signatures:**
```dart
// BLoC
class AuthBloc extends Bloc<AuthEvent, AuthState> {
  AuthBloc(this._authRepo) : super(AuthInitial()) {
    on<LoginRequested>(_onLoginRequested);
  }
}

// Cubit (simpler)
class CounterCubit extends Cubit<int> {
  CounterCubit() : super(0);
  void increment() => emit(state + 1);
}

// UI
BlocBuilder<AuthBloc, AuthState>(
  builder: (context, state) {
    if (state is AuthLoading) return CircularProgressIndicator();
    if (state is AuthSuccess) return HomeScreen();
    return LoginScreen();
  },
)
```

**Characteristics:**
- Event-driven (BLoC) or method-driven (Cubit)
- Strong separation of concerns
- Highly testable (bloc_test package)
- More boilerplate than Provider
- State is immutable (new state objects emitted)

---

## Riverpod

**Prevalence:** Growing fast, especially in newer projects.

**Folder structure:**
```
lib/
├── providers/         # Riverpod providers (NOT ChangeNotifier)
├── models/
├── repositories/
├── screens/
└── widgets/
```

**Code signatures:**
```dart
// Provider definitions (often in same file as model or separate providers/ dir)
final userProvider = FutureProvider<User>((ref) async {
  return ref.watch(userRepositoryProvider).getUser();
});

// With code generation (@riverpod annotation)
@riverpod
Future<User> user(UserRef ref) async {
  return ref.watch(userRepositoryProvider).getUser();
}

// UI (ConsumerWidget instead of StatelessWidget)
class UserScreen extends ConsumerWidget {
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(userProvider);
    return user.when(
      data: (user) => Text(user.name),
      loading: () => CircularProgressIndicator(),
      error: (e, s) => Text('Error: $e'),
    );
  }
}
```

**Characteristics:**
- No `BuildContext` needed for state access
- Compile-safe — no runtime ProviderNotFoundException
- Auto-dispose by default
- `ref.watch` for reactive, `ref.read` for one-shot
- Can use code generation (`@riverpod`) or manual declaration

---

## GetX

**Prevalence:** Very popular in South/Southeast Asian markets, YouTube tutorial ecosystem.

**Folder structure:**
```
lib/
├── controllers/       # GetxController classes
├── bindings/          # Dependency injection setup per route
├── views/ (or pages/)
├── models/
├── services/
└── routes/
```

**Code signatures:**
```dart
// Controller
class HomeController extends GetxController {
  var count = 0.obs;  // Observable
  void increment() => count++;
}

// Binding
class HomeBinding extends Bindings {
  void dependencies() {
    Get.lazyPut(() => HomeController());
  }
}

// Route
GetPage(name: '/home', page: () => HomeView(), binding: HomeBinding())

// UI
Obx(() => Text('${controller.count}'))

// Navigation
Get.to(DetailPage());
Get.toNamed('/detail');
```

**Characteristics:**
- All-in-one (state, routing, DI, i18n, dialogs)
- `.obs` makes any type reactive
- `Obx()` widget for reactive UI
- Minimal boilerplate
- Controversial in Flutter community (large API surface, global state)
- Often used partially (just routing, or just state management)

---

## Clean Architecture

**Prevalence:** Senior-led teams, projects expecting long maintenance.

**Folder structure:**
```
lib/
├── core/
│   ├── error/
│   ├── usecases/
│   └── utils/
├── features/
│   ├── auth/
│   │   ├── data/
│   │   │   ├── datasources/
│   │   │   ├── models/
│   │   │   └── repositories/
│   │   ├── domain/
│   │   │   ├── entities/
│   │   │   ├── repositories/
│   │   │   └── usecases/
│   │   └── presentation/
│   │       ├── bloc/ (or provider/)
│   │       ├── pages/
│   │       └── widgets/
```

**Code signatures:**
```dart
// Use case
class GetUser implements UseCase<User, UserParams> {
  final UserRepository repository;
  Future<Either<Failure, User>> call(UserParams params) {
    return repository.getUser(params.id);
  }
}

// Repository interface (domain layer)
abstract class UserRepository {
  Future<Either<Failure, User>> getUser(String id);
}

// Repository implementation (data layer)
class UserRepositoryImpl implements UserRepository {
  final UserRemoteDataSource remoteDataSource;
  final UserLocalDataSource localDataSource;
}
```

**Characteristics:**
- Three layers: data → domain → presentation
- Use cases encapsulate business logic
- Repository pattern with abstract interfaces
- `Either<Failure, Success>` error handling (dartz or fpdart package)
- Entities (domain) vs Models (data) distinction
- Feature-first organization

---

## MVVM

**Folder structure:**
```
lib/
├── models/
├── viewmodels/ (or view_models/)
├── views/ (or screens/)
├── services/
└── locators/ (service locator setup)
```

**Code signatures:**
```dart
class UserViewModel extends ChangeNotifier {
  final UserService _userService;
  
  ViewState _state = ViewState.idle;
  ViewState get state => _state;
  
  User? _user;
  User? get user => _user;
  
  Future<void> loadUser() async {
    _state = ViewState.busy;
    notifyListeners();
    _user = await _userService.getUser();
    _state = ViewState.idle;
    notifyListeners();
  }
}
```

**Characteristics:**
- ViewModel sits between View and Model
- Often uses `stacked` package (previously `provider_architecture`)
- ViewState enum (idle, busy, error) for loading states
- One ViewModel per View (1:1 relationship)
- Services accessed via service locator (GetIt)

---

## Feature-First

Not a state management choice but an organizational approach that wraps any of the above.

**Folder structure:**
```
lib/
├── core/               # Shared utilities, theme, constants
├── features/
│   ├── auth/
│   │   ├── auth_screen.dart
│   │   ├── auth_provider.dart (or auth_bloc.dart)
│   │   ├── auth_service.dart
│   │   └── auth_model.dart
│   ├── home/
│   ├── profile/
│   └── settings/
└── shared/             # Shared widgets, models
```

**Characteristics:**
- Each feature is self-contained
- Reduces cross-feature coupling
- Scales well for large teams (one team per feature)
- Can use any state management inside features

---

## Hybrid Patterns

Real projects often mix patterns. Common combinations:

1. **Provider (global) + BLoC (feature)** — Provider for app-wide state (auth, theme), BLoC for complex feature state
2. **GetX (routing only) + Provider (state)** — GetX navigation convenience without its state management
3. **Riverpod + freezed** — Riverpod for state, freezed for immutable data classes
4. **Clean Architecture + BLoC** — Clean layers with BLoC in presentation layer
5. **Provider + raw Maps** — Provider for state management, no typed models (common in rapid prototyping)

When documenting hybrids, note which pattern is used where and whether the mixing is intentional (different needs) or accidental (migration in progress).
