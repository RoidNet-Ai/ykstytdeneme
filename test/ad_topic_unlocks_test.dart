import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:yks_tyt_deneme/features/topics/topic_list_page.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('rewarded videos stop at 40 percent of the paid questions', () async {
    // A topic with 26 paid questions: 40% is 10, so only the first video pays.
    expect(await AdTopicUnlocks.grantsLeft('hiz'), 3);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 10);
    expect(await AdTopicUnlocks.grant('hiz', 10, 26), 0);
    expect(await AdTopicUnlocks.of('hiz'), 10);
    expect(AdTopicUnlocks.roomFor(26, 10), 0, reason: 'the ceiling is reached');
    expect(AdTopicUnlocks.roomFor(26, 5), 5);
  });

  test('a small topic cannot be opened by repeated videos', () async {
    // 10 paid questions: 40% is 4, so three videos open 4 and six stay locked.
    var total = 0;
    for (var i = 0; i < 3; i++) {
      total += await AdTopicUnlocks.grant('az', 10, 10);
    }
    expect(total, 4);
    expect(await AdTopicUnlocks.of('az'), 4);
    expect(AdTopicUnlocks.roomFor(10, 4), 0);
    expect(AdTopicUnlocks.roomFor(1, 0), 0);
    expect(AdTopicUnlocks.roomFor(0, 0), 0);
  });
}
