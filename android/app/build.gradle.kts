plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}
android {
    namespace = "com.nexusosint"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.nexusosint"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
    }
}
chaquopy {
    defaultConfig {
        version = "3.12"
        pip { install("sherlock-project==0.16.2") }
    }
}
