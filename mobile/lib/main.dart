import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:purchases_flutter/purchases_flutter.dart';

import 'core/config/app_config.dart';
import 'core/theme/astro_theme.dart';
import 'features/astro_repository.dart';
import 'features/kundli/presentation/kundli_screen.dart';
import 'features/numerology/presentation/loshu_grid_screen.dart';
import 'features/onboarding/presentation/birth_input_screen.dart';
import 'features/palmistry/presentation/palm_scanner_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  final rcKey = Platform.isIOS
      ? AppConfig.revenueCatAppleKey
      : AppConfig.revenueCatGoogleKey;
  if (rcKey.isNotEmpty) {
    await Purchases.configure(PurchasesConfiguration(rcKey));
  }

  runApp(const ProviderScope(child: AstroAIApp()));
}

class AstroAIApp extends ConsumerWidget {
  const AstroAIApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authStateProvider);

    return MaterialApp(
      title: 'AstroAI',
      debugShowCheckedModeBanner: false,
      theme: AstroTheme.darkTheme,
      home: authState.when(
        loading: () => const Scaffold(
          body: Center(child: CircularProgressIndicator(color: AstroColors.gold)),
        ),
        error: (_, __) => const _AuthScreen(),
        data: (user) => user == null ? const _AuthScreen() : const _MainShell(),
      ),
    );
  }
}

class _AuthScreen extends ConsumerStatefulWidget {
  const _AuthScreen();

  @override
  ConsumerState<_AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends ConsumerState<_AuthScreen> {
  final _identController = TextEditingController();
  final _passwordController = TextEditingController();
  final _nameController = TextEditingController();
  bool _isRegister = false;

  @override
  void dispose() {
    _identController.dispose();
    _passwordController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final notifier = ref.read(authStateProvider.notifier);
    if (_isRegister) {
      await notifier.register(
        email: _identController.text.trim(),
        password: _passwordController.text,
        fullName: _nameController.text.trim(),
      );
    } else {
      await notifier.login(
        _identController.text.trim(),
        _passwordController.text,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: CosmicGlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    'AstroAI',
                    style: Theme.of(context).textTheme.displaySmall,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Vedic Jyotish • Palmistry • Lo Shu Numerology',
                    style: Theme.of(context).textTheme.bodySmall,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 24),
                  if (_isRegister) ...[
                    TextField(
                      controller: _nameController,
                      decoration: const InputDecoration(labelText: 'Full Name'),
                    ),
                    const SizedBox(height: 12),
                  ],
                  TextField(
                    controller: _identController,
                    decoration: InputDecoration(
                      labelText: _isRegister ? 'Email Address' : 'Email or Phone',
                    ),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _passwordController,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Password'),
                  ),
                  const SizedBox(height: 18),
                  ElevatedButton(
                    onPressed: _submit,
                    child: Text(_isRegister ? 'Create Account' : 'Sign In'),
                  ),
                  TextButton(
                    onPressed: () => setState(() => _isRegister = !_isRegister),
                    child: Text(
                      _isRegister
                          ? 'Already have an account? Sign In'
                          : 'New to AstroAI? Create Account (10 Free Credits)',
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _MainShell extends ConsumerStatefulWidget {
  const _MainShell();

  @override
  ConsumerState<_MainShell> createState() => _MainShellState();
}

class _MainShellState extends ConsumerState<_MainShell> {
  int _selectedIndex = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadInitialProfile());
  }

  Future<void> _loadInitialProfile() async {
    try {
      final profiles =
          await ref.read(astroRepositoryProvider).listBirthProfiles();
      if (profiles.isNotEmpty && mounted) {
        ref.read(activeProfileProvider.notifier).state = profiles.first;
      } else if (mounted) {
        setState(() => _selectedIndex = 3);
      }
    } catch (_) {
      // User can add a birth profile in Birth Setup tab
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      const KundliScreen(),
      const PalmScannerScreen(),
      const LoShuGridScreen(),
      BirthInputScreen(onSaved: () => setState(() => _selectedIndex = 0)),
    ];

    return Scaffold(
      body: IndexedStack(index: _selectedIndex, children: pages),
      bottomNavigationBar: NavigationBar(
        backgroundColor: AstroColors.deepIndigo,
        indicatorColor: AstroColors.gold.withValues(alpha: 0.22),
        selectedIndex: _selectedIndex,
        onDestinationSelected: (idx) => setState(() => _selectedIndex = idx),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.auto_awesome_outlined),
            selectedIcon: Icon(Icons.auto_awesome, color: AstroColors.gold),
            label: 'Kundli',
          ),
          NavigationDestination(
            icon: Icon(Icons.pan_tool_outlined),
            selectedIcon: Icon(Icons.pan_tool, color: AstroColors.gold),
            label: 'Palmistry',
          ),
          NavigationDestination(
            icon: Icon(Icons.grid_on_outlined),
            selectedIcon: Icon(Icons.grid_on, color: AstroColors.gold),
            label: 'Lo Shu',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_pin_circle_outlined),
            selectedIcon: Icon(Icons.person_pin_circle, color: AstroColors.gold),
            label: 'Birth Setup',
          ),
        ],
      ),
    );
  }
}
