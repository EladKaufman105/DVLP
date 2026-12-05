plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Version: VERSION file (name) and the number of commits in git (code, monotonic; CI checks out full history).
val dvlpVersionName: String = rootProject.file("VERSION").readText().trim()
val dvlpVersionCode: Int = (findProperty("DVLP_VERSION_CODE") as String?)?.toInt() ?: try {
    val p = ProcessBuilder("git", "rev-list", "--count", "HEAD").directory(rootProject.projectDir).redirectErrorStream(true).start()
    p.inputStream.bufferedReader().readText().trim().also { p.waitFor() }.toInt()
} catch (e: Exception) { 1 }

// Release signing: keystore path and passwords come from the environment (set by the CI workflow), never from files in the repo.
val dvlpStoreFile: String? = System.getenv("DVLP_STORE_FILE")?.takeIf { it.isNotBlank() }
val dvlpKeyPass: String? = (System.getenv("DVLP_STORE_PASS") ?: System.getenv("DVLP_KEY_PASS"))?.takeIf { it.isNotBlank() }

android {
    namespace = "com.eladkaufman.dvlp"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.eladkaufman.dvlp"
        minSdk = 26
        targetSdk = 35
        versionCode = dvlpVersionCode
        versionName = dvlpVersionName
    }

    signingConfigs {
        if (dvlpStoreFile != null && dvlpKeyPass != null) {
            create("release") {
                storeFile = file(dvlpStoreFile)
                storePassword = dvlpKeyPass
                keyAlias = "dvlp"
                keyPassword = dvlpKeyPass
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            // Without the env vars (local builds) the APK is signed with the debug key: it installs, but it is not a release.
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    lint {
        checkReleaseBuilds = false
        abortOnError = false
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("androidx.core:core-splashscreen:1.0.1")
}
