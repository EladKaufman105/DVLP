plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.eladkaufman.dvlp"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.eladkaufman.dvlp"
        minSdk = 26
        targetSdk = 35
        versionCode = (findProperty("DVLP_VERSION_CODE") as String?)?.toInt() ?: 1
        versionName = "1.0.0"
    }

    signingConfigs {
        create("release") {
            storeFile = rootProject.file(property("DVLP_STORE_FILE") as String)
            storePassword = property("DVLP_STORE_PASSWORD") as String
            keyAlias = property("DVLP_KEY_ALIAS") as String
            keyPassword = property("DVLP_KEY_PASSWORD") as String
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("release")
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
