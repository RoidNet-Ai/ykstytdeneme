import 'package:material_ui/material_ui.dart';

import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';
import '../../core/theme/app_theme.dart';

enum OptionState { normal, selected, correct, wrong, dimmed }

class OptionTile extends StatelessWidget {
  const OptionTile({
    super.key,
    required this.letter,
    required this.text,
    required this.state,
    required this.onTap,
  });

  final String letter;
  final String text;
  final OptionState state;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    Color border = scheme.outlineVariant;
    Color fill = scheme.surfaceContainerLow;
    Color badge = scheme.surfaceContainerHighest;
    Color badgeText = scheme.onSurface;
    IconData? icon;
    switch (state) {
      case OptionState.selected:
        border = scheme.primary;
        fill = scheme.primaryContainer.withValues(alpha: 0.5);
        badge = scheme.primary;
        badgeText = scheme.onPrimary;
      case OptionState.correct:
        final c = AppColors.success(context);
        border = c;
        fill = c.withValues(alpha: 0.14);
        badge = c;
        badgeText = Theme.of(context).brightness == Brightness.dark
            ? Colors.black
            : Colors.white;
        icon = Icons.check_rounded;
      case OptionState.wrong:
        final c = AppColors.error(context);
        border = c;
        fill = c.withValues(alpha: 0.14);
        badge = c;
        badgeText = Theme.of(context).brightness == Brightness.dark
            ? Colors.black
            : Colors.white;
        icon = Icons.close_rounded;
      case OptionState.dimmed:
      case OptionState.normal:
        break;
    }
    return Semantics(
      button: true,
      selected: state == OptionState.selected,
      label: S(AppScope.of(context).lang).f('secenek', {'l': letter, 't': text}),
      child: Opacity(
        opacity: state == OptionState.dimmed ? 0.6 : 1,
        child: Material(
          color: fill,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(
              color: border,
              width: state == OptionState.normal ||
                      state == OptionState.dimmed
                  ? 1
                  : 2,
            ),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 60),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 10,
                ),
                child: Row(
                  children: [
                    CircleAvatar(
                      radius: 16,
                      backgroundColor: badge,
                      // The letter stays on the avatar in every state. It used to
                      // be replaced by the tick, so a marked list read A, tick, C,
                      // D, E - and a learner told "the answer is B" could not
                      // find B on it.
                      child: Text(
                        letter,
                        style: TextStyle(
                          color: badgeText,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        text,
                        style: Theme.of(context)
                            .textTheme
                            .bodyLarge
                            ?.copyWith(height: 1.3, fontSize: 17),
                      ),
                    ),
                    if (icon != null) ...[
                      const SizedBox(width: 8),
                      Icon(icon, size: 20, color: badge),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Question text. A long passage (separated by a blank line) is shown in its
/// own panel, and the actual question is emphasised below it.
class QuestionText extends StatelessWidget {
  const QuestionText(this.text, {super.key});
  final String text;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final theme = Theme.of(context).textTheme;
    final parts = text.split('\n\n');
    if (parts.length < 2) {
      return Text(
        text,
        style: theme.titleLarge?.copyWith(height: 1.4, fontWeight: FontWeight.w800),
      );
    }
    final passage = parts.sublist(0, parts.length - 1).join('\n\n');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: scheme.surfaceContainerHighest.withValues(alpha: 0.6),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Text(passage, style: theme.bodyLarge?.copyWith(height: 1.5)),
        ),
        const SizedBox(height: 14),
        Text(
          parts.last,
          style: theme.titleLarge?.copyWith(height: 1.4, fontWeight: FontWeight.w800),
        ),
      ],
    );
  }
}
