import 'package:material_ui/material_ui.dart';

import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';

import '../../core/config/app_config.dart';

String formatDate(DateTime d) => '${d.day}.${d.month}.${d.year}';

/// Asks for the exam year. A year with an official ÖSYM date uses it; any
/// other year asks the student to enter the date by hand. Local only.
Future<void> pickExamDate(BuildContext context, ProgressStore store) async {
  final now = DateTime.now();
  final year = await showDialog<int>(
    context: context,
    builder: (c) => SimpleDialog(
      title: Text(S(AppScope.of(context).lang).t('hangi_yil')),
      children: [
        for (final y in [now.year, now.year + 1, now.year + 2])
          SimpleDialogOption(
            onPressed: () => Navigator.pop(c, y),
            child: Text(
              AppConfig.officialTytDates[y] != null
                  ? S(AppScope.of(context).lang).f('osym_tarihli', {
                      'y': '$y',
                      'd': formatDate(AppConfig.officialTytDates[y]!),
                    })
                  : S(AppScope.of(context).lang)
                      .f('osym_tarihi_yok', {'y': '$y'}),
            ),
          ),
      ],
    ),
  );
  if (year == null || !context.mounted) return;
  final official = AppConfig.officialTytDates[year];
  if (official != null && !official.isBefore(now)) {
    await store.setExamYear(year);
    return;
  }
  final d = await showDatePicker(
    context: context,
    helpText:
        S(AppScope.of(context).lang).f('sinav_tarihini_gir', {'y': '$year'}),
    initialDate: DateTime(year, 6, 20),
    firstDate: now,
    lastDate: DateTime(now.year + 4, 12, 31),
  );
  if (d != null) await store.setExamDate(d, year: year);
}
