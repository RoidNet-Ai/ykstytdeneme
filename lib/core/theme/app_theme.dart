import '../models/question.dart';
import 'package:material_ui/material_ui.dart';

class AppColors {
  AppColors._();

  static const Color seed = Color(0xFF2962FF);
  static const Color amber = Color(0xFFF59E0B);
  static const Color successLight = Color(0xFF166534);
  static const Color successDark = Color(0xFF4ADE80);
  static const Color errorLight = Color(0xFFB91C1C);
  static const Color errorDark = Color(0xFFFCA5A5);

  static Color success(BuildContext c) =>
      Theme.of(c).brightness == Brightness.dark ? successDark : successLight;
  static Color error(BuildContext c) =>
      Theme.of(c).brightness == Brightness.dark ? errorDark : errorLight;

  static const Color turkce = Color(0xFFB45309);
  static const Color matematik = Color(0xFF1D4ED8);
  static Color subjectColor(BuildContext c, Subject s) {
    final dark = Theme.of(c).brightness == Brightness.dark;
    switch (s) {
      case Subject.turkce:
        return dark ? const Color(0xFFFBBF77) : turkce;
      case Subject.matematik:
        return dark ? const Color(0xFF93B4FF) : matematik;
      case Subject.sosyal:
        return dark ? const Color(0xFF6EE7B7) : const Color(0xFF047857);
      case Subject.fen:
        return dark ? const Color(0xFFD8B4FE) : const Color(0xFF7E22CE);
    }
  }

  static Color subject(BuildContext c, bool isTurkce) {
    final dark = Theme.of(c).brightness == Brightness.dark;
    if (isTurkce) return dark ? const Color(0xFFFBBF77) : turkce;
    return dark ? const Color(0xFF93B4FF) : matematik;
  }
}

class AppTheme {
  AppTheme._();

  static ThemeData build(Brightness brightness) {
    final scheme = ColorScheme.fromSeed(
      seedColor: AppColors.seed,
      brightness: brightness,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      fontFamily: 'PT Sans',
      fontFamilyFallback: const ['Almarai', 'DejaVuSans'],
      cardTheme: CardThemeData(
        elevation: 0,
        margin: EdgeInsets.zero,
        color: scheme.surfaceContainerLow,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      appBarTheme: AppBarTheme(
        centerTitle: false,
        backgroundColor: scheme.surface,
        scrolledUnderElevation: 0,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
          textStyle: TextStyle(
            fontFamily: 'PT Sans',
            fontFamilyFallback: ['Almarai', 'DejaVuSans'],
            fontSize: 16,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
        ),
      ),
    );
  }
}
