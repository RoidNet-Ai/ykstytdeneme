import 'package:material_ui/material_ui.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../core/config/iap_config.dart';
import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../../widgets/back_scope.dart';

/// One page of the first-launch intro.
class _IntroPage {
  const _IntroPage(this.icon, this.title, this.body);
  final IconData icon;
  final String title;
  final String body;
}

/// First launch: three short intro pages, then the Pro paywall as the last
/// step. If the paywall is closed, a one-time welcome offer follows when the
/// store has one (the paywall page handles that).
class OnboardingPage extends StatefulWidget {
  const OnboardingPage({super.key, required this.onDone});

  /// Called when the intro and the paywall step are finished.
  final VoidCallback onDone;

  @override
  State<OnboardingPage> createState() => _OnboardingPageState();
}

class _OnboardingPageState extends State<OnboardingPage> {
  final _controller = PageController();
  int _page = 0;
  bool _busy = false;

  List<_IntroPage> _pages(BuildContext context) {
    final t = S(AppScope.of(context).lang);
    return [
      _IntroPage(
        Icons.event_note_rounded,
        t.t('ob_plan_hazir'),
        t.t('ob_plan_hazir_alt'),
      ),
      _IntroPage(
        Icons.menu_book_rounded,
        t.t('ob_konu_konu'),
        t.t('ob_konu_konu_alt'),
      ),
      _IntroPage(
        Icons.timer_rounded,
        t.t('ob_deneme'),
        t.t('ob_deneme_alt'),
      ),
    ];
  }

  Future<void> _next() async {
    if (_busy) return;
    if (_page < _pages(context).length - 1) {
      await _controller.nextPage(
          duration: const Duration(milliseconds: 280), curve: Curves.easeOut);
      return;
    }
    setState(() => _busy = true);
    // Leave onboarding for good BEFORE anything else happens. onDone() swaps
    // this page for the app, so the paywall is opened on top of the app and
    // its result is never awaited. Awaiting the paywall route was the dead
    // end: closing it replaces that route with the welcome offer, which
    // orphans the future being awaited and leaves the last button stuck.
    final navigator = Navigator.of(context, rootNavigator: true);
    setState(() => _busy = false);
    widget.onDone();
    // The flag keeps showOnce from showing the paywall a second time. A
    // failure here must never hold the user on onboarding.
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool('pw_shown_first', true);
    } catch (e) {
      debugPrint('onboarding flag: $e');
    }
    // Only when the store plans can load, so nobody sees an empty paywall.
    Offering? plans;
    try {
      plans = await ProService.offering(IAPConfig.offeringDefault);
    } catch (e) {
      debugPrint('onboarding offering: $e');
    }
    if (plans != null) {
      PaywallPage.openOn(navigator, source: PaywallSource.firstOpen);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final pages = _pages(context);
    final last = _page == pages.length - 1;
    return BackScope(
      message: S(AppScope.of(context).lang).t('cikmak_icin_geri'),
      onBack: () {
        if (_page == 0) return false;
        _controller.previousPage(
            duration: const Duration(milliseconds: 280), curve: Curves.easeOut);
        return true;
      },
      child: Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: PageView.builder(
                controller: _controller,
                itemCount: pages.length,
                onPageChanged: (i) => setState(() => _page = i),
                itemBuilder: (_, i) {
                  final p = pages[i];
                  return Padding(
                    padding: const EdgeInsets.fromLTRB(24, 32, 24, 8),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 160,
                          height: 160,
                          decoration: const BoxDecoration(
                            shape: BoxShape.circle,
                            gradient: LinearGradient(
                              begin: Alignment.topLeft,
                              end: Alignment.bottomRight,
                              colors: [Color(0xFF2962FF), Color(0xFF1A237E)],
                            ),
                          ),
                          child: Icon(p.icon, size: 80, color: Colors.white),
                        ),
                        const SizedBox(height: 36),
                        Text(
                          p.title,
                          textAlign: TextAlign.center,
                          style: Theme.of(context)
                              .textTheme
                              .headlineSmall
                              ?.copyWith(fontWeight: FontWeight.w900),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          p.body,
                          textAlign: TextAlign.center,
                          style: Theme.of(context).textTheme.bodyLarge,
                        ),
                      ],
                    ),
                  );
                },
              ),
            ),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                for (var i = 0; i < pages.length; i++)
                  AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    margin: const EdgeInsets.symmetric(horizontal: 4),
                    width: i == _page ? 22 : 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: i == _page
                          ? scheme.primary
                          : scheme.outlineVariant,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
              ],
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 20, 24, 24),
              child: FilledButton(
                onPressed: _busy ? null : _next,
                style: FilledButton.styleFrom(
                    minimumSize: const Size.fromHeight(54)),
                child: Text(last ? S(AppScope.of(context).lang).t('basla') : S(AppScope.of(context).lang).t('ileri')),
              ),
            ),
          ],
        ),
      ),
    ),
    );
  }
}
