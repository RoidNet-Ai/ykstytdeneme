import 'dart:convert';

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

  static Future<QuestionBank> load([AssetBundle? bundle]) async {
    final raw = await (bundle ?? rootBundle).loadString(
      'assets/data/questions.json',
    );
    return QuestionBank(await compute(_parseBank, raw));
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
