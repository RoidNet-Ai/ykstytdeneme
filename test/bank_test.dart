import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';

void main() {
  final raw = File('assets/data/questions.json').readAsStringSync();
  final qs = (jsonDecode(raw) as List)
      .cast<Map<String, dynamic>>()
      .map(Question.fromJson)
      .toList();

  test('bank has both subjects with enough questions', () {
    expect(qs.where((q) => q.subject == Subject.turkce).length, greaterThanOrEqualTo(30));
    expect(qs.where((q) => q.subject == Subject.matematik).length, greaterThanOrEqualTo(30));
    expect(qs.where((q) => q.subject == Subject.sosyal).length, greaterThanOrEqualTo(20));
    expect(qs.where((q) => q.subject == Subject.fen).length, greaterThanOrEqualTo(20));
  });

  test('every question is well formed', () {
    final ids = <String>{};
    for (final q in qs) {
      expect(ids.add(q.id), isTrue, reason: 'duplicate id ${q.id}');
      expect(q.options.length, 5, reason: q.id);
      expect(q.options.toSet().length, 5, reason: '${q.id} repeats an option');
      expect(q.answer, inInclusiveRange(0, 4), reason: q.id);
      expect(q.text.trim(), isNotEmpty, reason: q.id);
      expect(q.explanation.trim().length, greaterThan(12), reason: q.id);
    }
  });

  test('answer positions are spread (no letter dominates)', () {
    final counts = List<int>.filled(5, 0);
    for (final q in qs.where((q) => q.subject == Subject.turkce)) {
      counts[q.answer]++;
    }
    expect(counts.reduce((a, b) => a > b ? a : b), lessThan(qs.length ~/ 2 * 0.6));
  });
}
