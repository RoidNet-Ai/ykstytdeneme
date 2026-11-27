import 'package:material_ui/material_ui.dart';

import '../../core/config/app_config.dart';
import '../../core/store/progress_store.dart';

String formatDate(DateTime d) => '${d.day}.${d.month}.${d.year}';

/// Asks for the exam year. A year with an official ÖSYM date uses it; any
/// other year asks the student to enter the date by hand. Local only.
Future<void> pickExamDate(BuildContext context, ProgressStore store) async {
  final now = DateTime.now();
  final year = await showDialog<int>(
    context: context,
    builder: (c) => SimpleDialog(
      title: const Text('Hangi yıl sınava giriyorsun?'),
      children: [
        for (final y in [now.year, now.year + 1, now.year + 2])
          SimpleDialogOption(
            onPressed: () => Navigator.pop(c, y),
            child: Text(
              AppConfig.officialTytDates[y] != null
                  ? '$y (ÖSYM: ${formatDate(AppConfig.officialTytDates[y]!)})'
                  : '$y (ÖSYM tarihi henüz yok, sen gir)',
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
    helpText: '$year sınav tarihini gir',
    initialDate: DateTime(year, 6, 20),
    firstDate: now,
    lastDate: DateTime(now.year + 4, 12, 31),
  );
  if (d != null) await store.setExamDate(d, year: year);
}
