import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("key.properties")
if (keystorePropertiesFile.exists()) {
    keystorePropertiesFile.inputStream().use { keystoreProperties.load(it) }
}

android {
    namespace = "com.roidnet.ykstytdeneme"
    compileSdk = 37
    ndkVersion = flutter.ndkVersion

    lint {
        checkReleaseBuilds = false
    }

    compileOptions {
        isCoreLibraryDesugaringEnabled = true
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "com.roidnet.ykstytdeneme"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = 36
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        if (keystorePropertiesFile.exists()) {
            create("release") {
                keyAlias = keystoreProperties["keyAlias"] as String
                keyPassword = keystoreProperties["keyPassword"] as String
                storeFile = file(keystoreProperties["storeFile"] as String)
                storePassword = keystoreProperties["storePassword"] as String
            }
        }
    }

    buildTypes {
        // AdMob app id: Google's public test id unless the pipeline passes
        // -PADMOB_APP_ID_ANDROID=ca-app-pub-xxxx~yyyy (real id, release only).
        val admobTestId = "ca-app-pub-3940256099942544~3347511713"
        // takeIf, not ?:: a property that arrives as an empty string is treated as
        // missing, because "?: " alone only fires on null and let "" through, which
        // made MobileAds throw at start before any app code ran.
        val admobAppId = (project.findProperty("ADMOB_APP_ID_ANDROID") as String?)
            ?.takeIf { it.isNotEmpty() } ?: admobTestId
        // No `profile {}` block: AGP 9's new DSL removed that build type.
        // Profile builds inherit the release placeholder below.
        debug {
            manifestPlaceholders["admobApplicationId"] = admobTestId
        }
        release {
            manifestPlaceholders["admobApplicationId"] = admobAppId
            // A release build must not ship an empty or Google-test AdMob app id.
            // An empty id throws at MobileAds init before any app code runs, and the
            // test id earns nothing while looking like it works. Fail the build here.
            if (gradle.startParameter.taskNames.any { it.contains("elease") } &&
                (admobAppId.isBlank() || admobAppId == admobTestId)
            ) {
                throw GradleException(
                    "Release build refused: AdMob app id resolves to '" + admobAppId + "'"
                )
            }
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            // Release key comes from CI secrets only; falls back to debug signing for test builds.
            signingConfig = if (keystorePropertiesFile.exists()) {
                signingConfigs.getByName("release")
            } else {
                signingConfigs.getByName("debug")
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}

dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")
}
