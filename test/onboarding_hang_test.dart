// The last onboarding button must reach the app even when the store never
// answers, and the paywall must still open on top of the app when it does.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/services/pro_service.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/core/theme/app_theme.dart';
import 'package:yks_tyt_deneme/features/onboarding/onboarding_page.dart';
import 'package:yks_tyt_deneme/features/paywall/paywall_page.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Stands in for the shell: onboarding first, then the app.
class _Host extends StatefulWidget {
  const _Host();

  @override
  State<_Host> createState() => _HostState();
}

class _HostState extends State<_Host> {
  bool _done = false;

  @override
  Widget build(BuildContext context) => _done
      ? const Scaffold(body: Text('HOME'))
      : OnboardingPage(onDone: () => setState(() => _done = true));
}

Future<void> _throughOnboarding(WidgetTester t) async {
  t.view.physicalSize = const Size(1170, 2532);
  t.view.devicePixelRatio = 3.0;
  addTearDown(t.view.reset);
  // The paywall reads its words from the string table, and the table hangs off
  // AppScope, so the host needs one the way the real shell provides it.
  final prefs = await SharedPreferences.getInstance();
  await t.pumpWidget(AppScope(
    store: ProgressStore(prefs),
    bank: QuestionBank(const []),
    child: MaterialApp(
      theme: AppTheme.build(Brightness.light),
      home: const _Host(),
    ),
  ));
  await t.pumpAndSettle();
  await t.tap(find.text('İleri'));
  await t.pumpAndSettle();
  await t.tap(find.text('İleri'));
  await t.pumpAndSettle();
  await t.tap(find.text('Başla'));
}

void main() {
  testWidgets('onboarding reaches the app while the store never answers', (
    t,
  ) async {
    SharedPreferences.setMockInitialValues({});
    // A store call that never returns, the way a stalled network does.
    ProService.offeringOverride = () => Completer<Offering?>().future;
    addTearDown(() => ProService.offeringOverride = null);
    await _throughOnboarding(t);
    // A few frames only: nowhere near the 5s cap on the store call.
    await t.pump();
    await t.pump(const Duration(milliseconds: 100));
    expect(find.text('HOME'), findsOneWidget);
    expect(find.byType(PaywallPage), findsNothing);
    // The capped call gives up later and must not open a paywall either.
    await t.pump(const Duration(seconds: 6));
    expect(find.text('HOME'), findsOneWidget);
    expect(find.byType(PaywallPage), findsNothing);
  });

  testWidgets('the paywall opens on top of the app when plans load', (
    t,
  ) async {
    SharedPreferences.setMockInitialValues({});
    final y = Package(
      'pro_yearly',
      PackageType.annual,
      StoreProduct('pro_yearly', 'd', 'pro_yearly', 4.99, r'$4.99', 'USD'),
      PresentedOfferingContext('default', null, null),
    );
    final offering = Offering('default', 'Pro', const {}, [y], annual: y);
    ProService.offeringOverride = () async => offering;
    addTearDown(() => ProService.offeringOverride = null);
    await _throughOnboarding(t);
    await t.pumpAndSettle();
    // The app was reached, then the paywall opened on top of it.
    expect(find.byType(PaywallPage), findsOneWidget);
  });
}
