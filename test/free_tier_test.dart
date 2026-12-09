import 'package:flutter_test/flutter_test.dart';
import 'package:yks_tyt_deneme/core/config/app_config.dart';

void main() {
  test('free tier is 35% of a topic, rounded, capped at 100', () {
    expect(AppConfig.freeCountForTopic(1000), 100);
    expect(AppConfig.freeCountForTopic(286), 100);
    expect(AppConfig.freeCountForTopic(100), 35);
    expect(AppConfig.freeCountForTopic(250), 88);
    expect(AppConfig.freeCountForTopic(30), 11);
    expect(AppConfig.freeCountForTopic(0), 0);
  });
}
