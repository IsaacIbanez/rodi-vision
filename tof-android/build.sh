#!/usr/bin/env bash
# Builds tof-android/build/tofcap.apk WITHOUT Gradle or Android Studio (one activity, no resources, no libraries):
# aapt2 (manifest) → javac → d8 → zipalign → apksigner (debug key).
#
#   JAVA_HOME=/path/to/jdk17  ANDROID_SDK=/path/to/sdk  bash tof-android/build.sh
#
# The SDK only needs:  sdkmanager "platforms;android-34" "build-tools;34.0.0"   (+ "platform-tools" for adb)
set -euo pipefail
: "${JAVA_HOME:?set JAVA_HOME to a JDK 11+}"
: "${ANDROID_SDK:?set ANDROID_SDK to the Android SDK folder}"
API="${ANDROID_API:-34}"
BT="$ANDROID_SDK/build-tools/${ANDROID_BUILD_TOOLS:-34.0.0}"
PLAT="$ANDROID_SDK/platforms/android-$API/android.jar"
EXT=""; BAT=""
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) EXT=".exe"; BAT=".bat";; esac

cd "$(dirname "$0")"
rm -rf build
mkdir -p build/classes build/dex

"$BT/aapt2$EXT" link -o build/base.apk -I "$PLAT" --manifest AndroidManifest.xml \
  --min-sdk-version 29 --target-sdk-version "$API" --version-code 1 --version-name 1.0
find src -name '*.java' > build/sources.txt
"$JAVA_HOME/bin/javac" --release 11 -Xlint:-options -cp "$PLAT" -d build/classes @build/sources.txt
"$JAVA_HOME/bin/jar" cf build/classes.jar -C build/classes .
"$BT/d8$BAT" --lib "$PLAT" --min-api 29 --output build/dex build/classes.jar
(cd build/dex && "$JAVA_HOME/bin/jar" uf ../base.apk classes.dex)
"$BT/zipalign$EXT" -f 4 build/base.apk build/aligned.apk
[ -f debug.keystore ] || "$JAVA_HOME/bin/keytool" -genkeypair -keystore debug.keystore -storepass android \
  -keypass android -alias debug -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Rodi ToF debug" >/dev/null 2>&1
"$BT/apksigner$BAT" sign --ks debug.keystore --ks-pass pass:android --key-pass pass:android \
  --out build/tofcap.apk build/aligned.apk
ls -l build/tofcap.apk
echo "OK → install with:  adb install -r tof-android/build/tofcap.apk   (or copy the APK to the phone and open it)"
