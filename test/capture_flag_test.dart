import 'package:flutter_test/flutter_test.dart';
import 'package:yks_tyt_deneme/core/services/pro_service.dart';

void main() {
  // The capture seam must be off unless the capture workflow passes it. A test
  // run is a normal build, so this is the shipped default: if the flag ever
  // becomes true by default, every user gets the paid content for free and this
  // test is what says so first.
  test('the capture flag is off in a normal build', () {
    expect(captureUnlocked, isFalse);
  });
}
