import 'package:flutter_test/flutter_test.dart';
import 'package:yks_tyt_deneme/core/config/app_config.dart';

void main() {
  test('free tier is a fixed 100 questions per topic, not a share of it', () {
    expect(AppConfig.freeCountForTopic(1000), 100);
    expect(AppConfig.freeCountForTopic(100), 100);
    expect(AppConfig.freeCountForTopic(250), 100);
    expect(AppConfig.freeCountForTopic(30), 30);
    expect(AppConfig.freeCountForTopic(0), 0);
  });
}
