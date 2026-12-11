import 'package:material_ui/material_ui.dart';

/// Section heading used on every screen.
class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.pageTitle});
  final String text;

  /// The title the screen already shows above this section. A header that says
  /// the same words twice reads as a screen nobody looked at, and the repeat is
  /// invisible in review because the two strings live in different files, so the
  /// comparison happens here instead of at each call site.
  final String? pageTitle;

  @override
  Widget build(BuildContext context) {
    if (pageTitle != null && pageTitle == text) return const SizedBox.shrink();
    return Padding(
        padding: const EdgeInsets.fromLTRB(4, 20, 4, 10),
        child: Text(
          text,
          style: Theme.of(context)
              .textTheme
              .titleMedium
              ?.copyWith(fontWeight: FontWeight.w800),
        ),
      );
  }
}

/// Linear progress with a fixed rounded look.
class ProgressBar extends StatelessWidget {
  const ProgressBar({super.key, required this.value, this.color});
  final double value;
  final Color? color;

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(6),
        child: LinearProgressIndicator(
          value: value.clamp(0, 1).toDouble(),
          minHeight: 8,
          color: color,
          backgroundColor:
              Theme.of(context).colorScheme.surfaceContainerHighest,
        ),
      );
}

/// Small number + label tile.
class StatTile extends StatelessWidget {
  const StatTile({
    super.key,
    required this.value,
    required this.label,
    required this.icon,
    this.color,
  });

  final String value;
  final String label;
  final IconData icon;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
        child: Column(
          children: [
            Icon(icon, color: color ?? scheme.primary),
            const SizedBox(height: 6),
            Text(
              value,
              style: Theme.of(context)
                  .textTheme
                  .titleLarge
                  ?.copyWith(fontWeight: FontWeight.w800),
            ),
            Text(
              label,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }
}
