import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'core/l10n/strings.dart';
import 'core/models/question.dart';
import 'core/store/progress_store.dart';
import 'core/theme/app_theme.dart';
import 'core/widgets/banner_ad_widget.dart';
import 'features/deneme/deneme_page.dart';
import 'features/home/home_page.dart';
import 'features/onboarding/onboarding_page.dart';
import 'features/paywall/paywall_page.dart';
import 'features/settings/settings_page.dart';
import 'features/stats/stats_page.dart';
import 'features/topics/topics_page.dart';

class YksApp extends StatelessWidget {
  const YksApp({super.key, required this.store, required this.bank});

  final ProgressStore store;
  final QuestionBank bank;

  @override
  Widget build(BuildContext context) {
    return AppScope(
      store: store,
      bank: bank,
      child: Builder(
        builder: (context) => MaterialApp(
          title: S(AppScope.of(context).lang).t('uygulama_adi'),
          debugShowCheckedModeBanner: false,
          theme: AppTheme.build(Brightness.light),
          darkTheme: AppTheme.build(Brightness.dark),
          themeMode: AppScope.of(context).themeMode,
          locale: Locale(AppScope.of(context).lang.name),
          supportedLocales: const [
            Locale('tr'),
            Locale('ar'),
            Locale('en'),
          ],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          home: const AppShell(),
        ),
      ),
    );
  }
}

class AppShell extends StatefulWidget {
  const AppShell({super.key, this.initialTab = 0, this.now});
  final int initialTab;

  /// Pinned by the store-frame test so the countdown in the home frame is the
  /// same number every run. Left null in the app, where it is today.
  final DateTime? now;

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  late int _tab = widget.initialTab;
  DateTime? _lastBack;

  @override
  void initState() {
    super.initState();
    // First open: show what Pro includes once, after the home screen is up.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      PaywallPage.showOnce(context, 'pw_shown_first', PaywallSource.firstOpen,
          delay: const Duration(milliseconds: 1500));
    });
  }

  void _goTo(int i) => setState(() => _tab = i);

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final t = S(store.lang);
    if (!store.onboarded) {
      return OnboardingPage(onDone: store.completeOnboarding);
    }
    final pages = [
      HomePage(onOpenTab: _goTo, now: widget.now),
      const TopicsPage(),
      const DenemePage(),
      const StatsPage(),
      const SettingsPage(),
    ];
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (didPop) return;
        if (_tab != 0) {
          _goTo(0);
          return;
        }
        final now = DateTime.now();
        if (_lastBack != null &&
            now.difference(_lastBack!) < const Duration(seconds: 2)) {
          SystemNavigator.pop();
          return;
        }
        _lastBack = now;
        ScaffoldMessenger.of(context)
          ..hideCurrentSnackBar()
          ..showSnackBar(SnackBar(
            content: Text(t.t('cikmak_icin_geri')),
            duration: const Duration(seconds: 2),
          ));
      },
      child: Scaffold(
        body: Column(children: [
          Expanded(child: IndexedStack(index: _tab, children: pages)),
          const BannerAdWidget(),
        ]),
        bottomNavigationBar: NavigationBar(
          selectedIndex: _tab,
          onDestinationSelected: _goTo,
          destinations: [
            NavigationDestination(
              icon: const Icon(Icons.home_outlined),
              selectedIcon: const Icon(Icons.home_rounded),
              label: t.t('ana_sayfa'),
            ),
            NavigationDestination(
              icon: const Icon(Icons.menu_book_outlined),
              selectedIcon: const Icon(Icons.menu_book_rounded),
              label: t.t('konular_tab'),
            ),
            NavigationDestination(
              icon: const Icon(Icons.timer_outlined),
              selectedIcon: const Icon(Icons.timer_rounded),
              label: t.t('deneme_tab'),
            ),
            NavigationDestination(
              icon: const Icon(Icons.insights_outlined),
              selectedIcon: const Icon(Icons.insights_rounded),
              label: t.t('istatistik'),
            ),
            NavigationDestination(
              icon: const Icon(Icons.settings_outlined),
              selectedIcon: const Icon(Icons.settings_rounded),
              label: t.t('ayarlar_tab'),
            ),
          ],
        ),
      ),
    );
  }
}
