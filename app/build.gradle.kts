
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
}

val apiBaseUrl = providers.gradleProperty("apiBaseUrl")
    .orElse("").get().trim().trimEnd('/')

require(apiBaseUrl.isEmpty() ||
    Regex("https://[A-Za-z0-9.-]+(?::[0-9]+)?").matches(apiBaseUrl)) {
    "apiBaseUrl must be an HTTPS origin (e.g. https://your-service.onrender.com)"
}

android {
    namespace = "com.clutchalarm.app"
    compileSdk = 36

    defaultConfig {
        buildConfigField("String", "API_BASE_URL", "\"$apiBaseUrl\"")
        applicationId = "com.clutchalarm.app"
        minSdk = 24
        targetSdk = 36
        versionCode = 4
        versionName = "0.1.3"
        manifestPlaceholders["appLabel"] = "@string/app_name"
        vectorDrawables.useSupportLibrary = true
}

    // 정식 배포용 릴리스 서명 설정
    signingConfigs {
        create("release") {
            storeFile = file(
                "${System.getProperty("user.home")}/clutch-signing/clutch-release.jks"
            )
            storePassword = System.getenv("CLUTCH_KEYSTORE_PASSWORD")
            keyAlias = "clutch"
            keyPassword = System.getenv("CLUTCH_KEY_PASSWORD")
        }
    }

    buildTypes {
        getByName("debug") {
            // 기존 디버그 설정 유지
            if (providers.gradleProperty("behaviorQa").orNull == "true") {
                applicationIdSuffix = ".behaviorqa"
                versionNameSuffix = "-behaviorqa"
                manifestPlaceholders["appLabel"] = "ClutchAlarm QA"
            }

            buildConfigField(
                "boolean",
                "QA_DIAGNOSTICS",
                (providers.gradleProperty("behaviorQa").orNull == "true").toString()
            )
        }

        
        getByName("release") {
            // 기존 정식 배포용 서명키 유지
            signingConfig = signingConfigs.getByName("release")

            // R8 코드 최적화 및 난독화 활성화
            isMinifyEnabled = true

            // 사용하지 않는 리소스 제거
            isShrinkResources = true

            // 코드 최적화 규칙 적용
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )       

            // 기존 QA 진단 기능 비활성화 유지
            buildConfigField("boolean", "QA_DIAGNOSTICS", "false")
        }

    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.10.00"))
    implementation("androidx.activity:activity-compose:1.11.0")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.datastore:datastore-preferences:1.1.7")
    implementation("androidx.work:work-runtime-ktx:2.10.1")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.4")
    implementation("androidx.lifecycle:lifecycle-viewmodel:2.9.4")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.9.0")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.10.2")
}

android.sourceSets.getByName("test").resources.srcDir("src/main/assets")
