import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:yks_tyt_deneme/features/topics/topic_list_page.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('three videos a topic a day, and the last paid question stays locked',
      () async {
    // A topic with 26 paid questions.
    expect(await AdTopicUnlocks.grantsLeft('hiz'), 3);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 10);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 10);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 5);
    expect(await AdTopicUnlocks.of('hiz'), 25);
    expect(await AdTopicUnlocks.grantsLeft('hiz'), 0);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 0);
  });

  test('an ad buys nothing when only the last paid question is left', () {
    expect(AdTopicUnlocks.roomFor(26, 25), 0);
    expect(AdTopicUnlocks.roomFor(26, 20), 5);
    expect(AdTopicUnlocks.roomFor(1, 0), 0);
    expect(AdTopicUnlocks.roomFor(0, 0), 0);
  });
}
