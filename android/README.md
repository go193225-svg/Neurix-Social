# NEURIX Social — Android App (WebView shell)

Creator & Owner: **MALIK HAFEEZ** · Connect. Share. Discover.

This is a **real, buildable Android application** that wraps the NEURIX Social web
platform in a native WebView shell. It is deliberately structured so a future
native app can replace the WebView without touching the backend.

> ⚠️ **Important:** the app loads your **published** NEURIX URL. A local
> `http://10.0.2.2:8000` address only works on the emulator. For a real device,
> deploy the Django app first (see the main README) and set `BASE_URL` below.

---

## 1. What's included

```
android/
├── settings.gradle
├── build.gradle
├── gradle.properties
├── app/
│   ├── build.gradle
│   ├── proguard-rules.pro
│   └── src/main/
│       ├── AndroidManifest.xml
│       ├── java/social/neurix/app/MainActivity.java
│       └── res/
│           ├── values/strings.xml
│           ├── values/colors.xml
│           ├── values/themes.xml
│           ├── drawable/splash_bg.xml
│           ├── mipmap-anydpi-v26/ic_launcher.xml
│           └── xml/network_security_config.xml
```

## 2. Configure the URL

Open `app/src/main/java/social/neurix/app/MainActivity.java` and set:

```java
private static final String BASE_URL = "https://your-neurix-app.onrender.com/";
```

For the Android **emulator** talking to a local Django server:

```java
private static final String BASE_URL = "http://10.0.2.2:8000/";
```

(`10.0.2.2` is the emulator's alias for your host machine's `localhost`.)

## 3. Build the APK

### Option A — Android Studio (easiest)

1. Install **Android Studio** (Hedgehog or newer) with the Android SDK.
2. **File → Open** → select the `android/` folder.
3. Let Gradle sync (first sync downloads dependencies).
4. **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
5. The APK lands in `android/app/build/outputs/apk/debug/app-debug.apk`.

### Option B — Command line

```bash
cd android
# Linux / macOS
./gradlew assembleDebug

# Windows (PowerShell / CMD)
gradlew.bat assembleDebug
```

Output: `app/build/outputs/apk/debug/app-debug.apk`

Install on a connected device:

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

### Release build (signed)

```bash
keytool -genkey -v -keystore neurix-release.jks -keyalg RSA \
        -keysize 2048 -validity 10000 -alias neurix

./gradlew assembleRelease
```

Add your signing config to `app/build.gradle` (see the commented block there).

## 4. VS Code workflow

1. Install the **Android** extension pack and the **Gradle for Java** extension.
2. Open the `android/` folder as the workspace root.
3. `Ctrl+Shift+P` → **Gradle: Refresh Gradle Project**.
4. `Ctrl+Shift+P` → **Tasks: Run Task** → `assembleDebug`.

## 5. Windows notes

- Install **JDK 17** (Temurin) and set `JAVA_HOME`.
- Install **Android SDK Command-line Tools** and set `ANDROID_HOME`
  (e.g. `C:\Users\<you>\AppData\Local\Android\Sdk`).
- Add `%ANDROID_HOME%\platform-tools` to `PATH` so `adb` works.
- If Gradle complains about the SDK path, create `android/local.properties`:

```properties
sdk.dir=C\:\\Users\\<you>\\AppData\\Local\\Android\\Sdk
```

## 6. Path to a native app

The WebView shell is intentionally thin. To migrate to native:

1. The backend already exposes a **REST API** at `/api/` (posts, users, stories,
   conversations, groups, pages) — use it from Retrofit/Ktor.
2. Replace `MainActivity`'s WebView with Jetpack Compose screens.
3. Reuse the same session/auth by adding token authentication to
   `REST_FRAMEWORK` settings (a `TokenAuthentication` or JWT class).
4. Real-time chat is already WebSocket-based at `/ws/chat/<id>/` — connect with
   OkHttp WebSockets.

No backend changes are required for step 1–2.
