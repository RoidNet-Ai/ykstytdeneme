import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

/// Guards the length cue per subject bank, against that subject's own chance
/// level.
///
/// The denominator is the rows where one option is strictly the longest. A row
/// whose maximum is tied gives the key no chance of being the unique longest,
/// so counting it in the denominator invents a floor that is not there: a bank
/// where only a third of the rows have a unique maximum has a chance of 20
/// percent per row, not of 6.7 percent over the whole bank. Measuring the share
/// of all rows instead is what let five maths banks sit near 1 percent and pass.
///
/// Chance is therefore 1/options on the unique-maximum rows. Red when the keyed
/// option is the unique longest more often than
/// max(1.5 x chance, chance + 3 standard errors) - material and outside noise
/// at that bank's size - or less often than
/// min(0.5 x chance, chance - 3 standard errors), the inverted cue.
///
/// NO-CUE, SMALL, TIE, BOUND and PASS do not fail, and each says why in its own
/// words. SMALL is a bank with fewer than thirty unique-maximum rows: at that
/// size the three-sigma band is wider than any bias worth acting on. The share
/// of all rows is printed beside the ratio as context, never as the verdict.
///
/// BOUND is for a bank that cannot reach the band by editing. It is read from
/// test/bank_length_cue_bounds.json, one entry per bank carrying the observed
/// rate, the chance, the row count and a sentence of reason, and the verdict
/// prints the recorded numbers beside the measured ones. An entry that no longer
/// matches the content prints STALE. A bank with no entry is never exempt.
///
/// The derivation column is printed for every bank but does not gate. In a bank
/// whose options are numbers and formulas, any row that carries a derivation
/// carries it in the key alone, because the distractors are other numbers: the
/// share of such rows is then set by how many derivations the bank has, not by
/// how well they are hidden. What the derivation must not do is make the key
/// longer than its distractors, and that is the length column above.
void main() {
  const subjects = ['turkce', 'matematik', 'sosyal', 'fen'];

  Map<String, dynamic> bounds() {
    final f = File('test/bank_length_cue_bounds.json');
    if (!f.existsSync()) return {};
    final raw = jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
    final out = <String, dynamic>{};
    for (final e in (raw['banks'] as List<dynamic>)) {
      final m = e as Map<String, dynamic>;
      out[m['bank'] as String] = m;
    }
    return out;
  }

  bool carriesDerivation(String s) {
    const ops = '+-×·*/=';
    final hasDigit = s.codeUnits.any((c) => c >= 0x30 && c <= 0x39);
    final hasOp = s.split('').any(ops.contains);
    return hasDigit && hasOp;
  }

  String judge(
      String bank, List<dynamic> qs, Map<String, dynamic> exempt) {
    final n = qs.length;
    final slots =
        ((qs.first as Map<String, dynamic>)['options'] as List).length;
    var uniq = 0, longest = 0, derived = 0, derivedOnly = 0;
    for (final raw in qs) {
      final q = raw as Map<String, dynamic>;
      final ans = q['answer'] as int;
      final opts = [for (final o in q['options'] as List) o as String];
      final lens = [for (final o in opts) o.length];
      final mx = lens.reduce((a, b) => a > b ? a : b);
      final flags = [for (final o in opts) carriesDerivation(o)];
      if (flags.contains(true)) {
        derived++;
        if (flags[ans] && flags.where((f) => f).length == 1) derivedOnly++;
      }
      if (lens.where((l) => l == mx).length != 1) continue;
      uniq++;
      if (lens[ans] == mx) longest++;
    }
    final share = longest / n;
    final deriv = derived == 0
        ? 'derivation=NO-CUE (no option carries a derivation)'
        : 'derivation=${(100 * derivedOnly / derived).toStringAsFixed(1)}% of '
            '$derived rows that carry one carry it in the key alone (context)';
    if (uniq == 0) {
      return 'NO-CUE $bank: every row ties for longest, so this bank has no '
          'length cue to measure and is not evidence either way; $deriv';
    }
    final chance = 1 / slots;
    final sd = math.sqrt(chance * (1 - chance) / uniq);
    final material = 1.5 * chance;
    final noise = chance + 3 * sd;
    final ceiling = material > noise ? material : noise;
    final floor =
        (0.5 * chance) < (chance - 3 * sd) ? 0.5 * chance : chance - 3 * sd;
    final obs = longest / uniq;
    final mult = obs / chance;
    final setBy =
        material > noise ? 'materiality (1.5x chance)' : 'noise (3 SE at n=$uniq)';
    final allowed = (ceiling * uniq).round();
    final floorRows = (floor * uniq).round();
    final rowsToChange = obs > ceiling
        ? longest - allowed
        : (obs < floor ? floorRows - longest : 0);
    final base = 'n=$n uniq=$uniq slots=$slots '
        'chance=${(chance * 100).toStringAsFixed(1)}% '
        'ceiling=${(ceiling * 100).toStringAsFixed(1)}% set by $setBy '
        'key-longest=$longest=${(100 * obs).toStringAsFixed(1)}% of uniq '
        '= ${mult.toStringAsFixed(2)}x chance '
        '(${(100 * share).toStringAsFixed(1)}% of all rows) '
        'rows to change=$rowsToChange';

    if (uniq < 30) {
      return 'SMALL $bank: $base, only $uniq unique-maximum rows - too few to '
          'judge either way; $deriv';
    }
    if (obs > ceiling) {
      final over = (obs - ceiling) * uniq;
      if (over < 1) {
        return 'TIE $bank: $base, over by ${over.toStringAsFixed(2)} of a row - '
            'a coin flip, not a defect; $deriv';
      }
      final e = exempt[bank];
      if (e != null) {
        final recObs = (e['observed'] as num).toDouble();
        final recChance = (e['chance'] as num).toDouble();
        final drift = ((obs - recObs) * uniq).abs();
        final stale =
            drift >= 1 || ((chance - recChance) * uniq).abs() >= 1;
        return 'BOUND $bank: $base, reviewed at '
            '${(recObs * 100).toStringAsFixed(1)}% of uniq against a chance of '
            '${(recChance * 100).toStringAsFixed(1)}% - ${e['reason']}'
            '${stale ? ' [STALE: the entry no longer matches the content, it drifts by ${drift.toStringAsFixed(1)} rows of observed rate]' : ''}; $deriv';
      }
      return 'RED $bank: $base; $deriv';
    }
    if (obs < floor) {
      final under = (floor - obs) * uniq;
      if (under < 1) {
        return 'TIE $bank: $base, under the floor of '
            '${(floor * 100).toStringAsFixed(1)}% by ${under.toStringAsFixed(2)} of a row; $deriv';
      }
      final e = exempt[bank];
      if (e != null) {
        return 'BOUND $bank: $base, floor=${(floor * 100).toStringAsFixed(1)}% - '
            '${e['reason']}; $deriv';
      }
      return 'RED-FLOOR $bank: $base, floor=${(floor * 100).toStringAsFixed(1)}% - '
          'the key is never the longest option, so the cue is inverted; $deriv';
    }
    return 'PASS $bank: $base; $deriv';
  }

  test('no subject bank carries a length cue, in either direction', () {
    final exempt = bounds();
    final qs = jsonDecode(File('assets/data/questions.json').readAsStringSync())
        as List<dynamic>;
    final reds = <String>[];
    for (final s in subjects) {
      final bank = qs
          .where((q) => (q as Map<String, dynamic>)['subject'] == s)
          .toList();
      final line = judge(s, bank, exempt);
      // ignore: avoid_print
      print(line);
      if (line.startsWith('RED')) reds.add(line);
    }
    expect(reds, isEmpty, reason: reds.join('\n'));
  });

  test('the allowlist names only banks that are still red', () {
    final qs = jsonDecode(File('assets/data/questions.json').readAsStringSync())
        as List<dynamic>;
    final exempt = bounds();
    for (final name in exempt.keys) {
      final bank =
          qs.where((q) => (q as Map<String, dynamic>)['subject'] == name).toList();
      final line = judge(name, bank, const {});
      expect(line.startsWith('RED') || line.startsWith('RED-FLOOR'), isTrue,
          reason: '$name is on the allowlist but reads "$line" - delete its '
              'entry, the guard now holds that bank on its own');
    }
  });
}
