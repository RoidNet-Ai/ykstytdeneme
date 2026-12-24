import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

enum Subject {
  turkce('turkce', 'Türkçe'),
  sosyal('sosyal', 'Sosyal Bilimler'),
  matematik('matematik', 'Matematik'),
  fen('fen', 'Fen Bilimleri');

  const Subject(this.key, this.label);
  final String key;
  final String label;

  static Subject fromKey(String key) =>
      Subject.values.firstWhere((s) => s.key == key);
}

class Question {
  const Question({
    required this.id,
    required this.subject,
    required this.topic,
    required this.text,
    required this.options,
    required this.answer,
    required this.explanation,
  });

  factory Question.fromJson(Map<String, dynamic> j) => Question(
        id: j['id'] as String,
        subject: Subject.fromKey(j['subject'] as String),
        topic: j['topic'] as String,
        text: j['q'] as String,
        options: List<String>.from(j['options'] as List),
        answer: j['answer'] as int,
        explanation: j['explanation'] as String,
      );

  final String id;
  final Subject subject;
  final String topic;
  final String text;
  final List<String> options;
  final int answer;
  final String explanation;

  static const letters = ['A', 'B', 'C', 'D', 'E'];

  /// Options whose text points at another option keep their order, because
  /// "hepsi" and "hicbiri" mean what they mean only where they were written.
  static const _linked = [
    'hepsi',
    'hiçbiri',
    'yukarıdaki',
    'all of the above',
    'none of the',
    'both of the',
    'neither of the',
  ];

  /// A copy with the options permuted by [rnd] and [answer] remapped to follow.
  ///
  /// The bank was shown in authored order, so any pattern among the wrong
  /// options - a run of numbers, the answer always second - was visible on the
  /// screen. A permutation per launch removes the pattern without touching the
  /// question.
  Question permuted(Random rnd) {
    if (options.length < 2) return this;
    if (options.any((o) => _linked.any(o.toLowerCase().contains))) return this;
    final order = List<int>.generate(options.length, (i) => i)..shuffle(rnd);
    return Question(
      id: id,
      subject: subject,
      topic: topic,
      text: text,
      options: [for (final i in order) options[i]],
      answer: order.indexOf(answer),
      explanation: explanation,
    );
  }
}

/// The bundled question bank.
class QuestionBank {
  QuestionBank(this.all) : _byId = {for (final q in all) q.id: q};

  final List<Question> all;
  final Map<String, Question> _byId;

  /// Decode and map off the UI isolate: the bank is several MB and a
  /// synchronous parse would stall cold start on low-end phones.
  static List<Question> _parseBank(String raw) {
    final list = (jsonDecode(raw) as List).cast<Map<String, dynamic>>();
    return list.map(Question.fromJson).toList();
  }

  /// Loads the bank and permutes every question's options.
  ///
  /// The seed is for tests: production passes none, so each launch shows a
  /// different order and a retake is not the same list twice. The screenshot
  /// test pins it so the frames it writes are reproducible.
  static Future<QuestionBank> load([AssetBundle? bundle, int? seed]) async {
    final raw = await (bundle ?? rootBundle).loadString(
      'assets/data/questions.json',
    );
    final parsed = await compute(_parseBank, raw);
    final rnd = Random(seed);
    return QuestionBank([for (final q in parsed) q.permuted(rnd)]);
  }

  Question? byId(String id) => _byId[id];

  List<Question> ofSubject(Subject s) =>
      all.where((q) => q.subject == s).toList();

  /// Topic names of a subject in first-appearance order.
  List<String> topics(Subject s) {
    final seen = <String>{};
    return [
      for (final q in ofSubject(s))
        if (seen.add(q.topic)) q.topic,
    ];
  }

  List<Question> ofTopic(Subject s, String topic) =>
      ofSubject(s).where((q) => q.topic == topic).toList();
}
