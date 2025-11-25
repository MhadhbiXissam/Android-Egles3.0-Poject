#!/usr/bin/env python3
import os
import sys
import subprocess
from pathlib import Path
from PIL import Image  # pip install pillow

# ---------------------------
# CONFIGURATION
# ---------------------------
PROJECT_NAME = "GLES3App"
PACKAGE_NAME = "com.example.gles3app"
MIN_GRADLE_VERSION = (8, 4)
ANDROID_SDK_ROOT = Path(os.environ.get("ANDROID_SDK_ROOT", "~/Android/Sdk")).expanduser()
ANDROID_NDK_HOME = Path(os.environ.get("ANDROID_NDK_HOME", ANDROID_SDK_ROOT / "ndk" / "25.2.9519653")).expanduser()
PROJECT_DIR = Path.cwd() / PROJECT_NAME
APP_DIR = PROJECT_DIR / "app"

# ---------------------------
# HELPERS
# ---------------------------
def run(cmd, cwd=None):
    print(f"> {cmd}")
    res = subprocess.run(cmd, shell=True, cwd=cwd)
    if res.returncode != 0:
        sys.exit(f"Command failed: {cmd}")

def get_system_gradle_version():
    try:
        out = subprocess.check_output(["gradle", "--version"], text=True)
        for line in out.splitlines():
            if line.startswith("Gradle "):
                ver = line.split()[1]
                major, minor, *_ = ver.split(".")
                return int(major), int(minor)
    except Exception:
        return None

def update_gradle_wrapper(project_dir, version="8.4"):
    run(f"gradle wrapper --gradle-version {version}", cwd=project_dir)

def create_launcher_icons(res_dir):
    """Create default 48x48 launcher icons as placeholders."""
    for size, folder in [(48, "mipmap-mdpi"), (72, "mipmap-hdpi"),
                         (96, "mipmap-xhdpi"), (144, "mipmap-xxhdpi"),
                         (192, "mipmap-xxxhdpi")]:
        path = res_dir / folder
        path.mkdir(parents=True, exist_ok=True)
        for icon_name in ["ic_launcher.png", "ic_launcher_round.png"]:
            img = Image.new("RGBA", (size, size), (255, 0, 0, 255))  # red square icon
            img.save(path / icon_name)

def create_project_structure():
    java_dir = APP_DIR / "src" / "main" / "java" / Path(*PACKAGE_NAME.split("."))
    java_dir.mkdir(parents=True, exist_ok=True)
    cpp_dir = APP_DIR / "src" / "main" / "cpp"
    cpp_dir.mkdir(parents=True, exist_ok=True)
    layout_dir = APP_DIR / "src" / "main" / "res" / "layout"
    layout_dir.mkdir(parents=True, exist_ok=True)
    values_dir = APP_DIR / "src" / "main" / "res" / "values"
    values_dir.mkdir(parents=True, exist_ok=True)
    res_dir = APP_DIR / "src" / "main" / "res"
    create_launcher_icons(res_dir)

    # settings.gradle
    (PROJECT_DIR / "settings.gradle").write_text(f'rootProject.name = "{PROJECT_NAME}"\ninclude(":app")\n')

    # gradle.properties
    (PROJECT_DIR / "gradle.properties").write_text(
        "android.useAndroidX=true\nandroid.enableJetifier=true\nandroid.suppressUnsupportedCompileSdk=34\n"
    )

    # build.gradle (root)
    (PROJECT_DIR / "build.gradle").write_text("""\
buildscript {
    repositories {
        google()
        mavenCentral()
    }
    dependencies {
        classpath "com.android.tools.build:gradle:8.1.0"
    }
}

allprojects {
    repositories {
        google()
        mavenCentral()
    }
}
""")

    # build.gradle (app)
    (APP_DIR / "build.gradle").write_text(f"""\
plugins {{
    id 'com.android.application'
}}

android {{
    namespace "{PACKAGE_NAME}"
    compileSdk 34

    defaultConfig {{
        applicationId "{PACKAGE_NAME}"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "1.0"

        externalNativeBuild {{
            cmake {{
                cppFlags ""
            }}
        }}

        ndk {{
            abiFilters "arm64-v8a", "armeabi-v7a", "x86_64"
        }}
    }}

    buildTypes {{
        release {{
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }}
    }}

    externalNativeBuild {{
        cmake {{
            path "src/main/cpp/CMakeLists.txt"
        }}
    }}

    compileOptions {{
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }}

    buildFeatures {{
        viewBinding true
    }}
}}

dependencies {{
    implementation 'androidx.appcompat:appcompat:1.6.1'
}}
""")

    # AndroidManifest.xml
    manifest = APP_DIR / "src" / "main" / "AndroidManifest.xml"
    manifest.write_text(f"""\
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <application
        android:allowBackup="true"
        android:label="{PROJECT_NAME}"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.AppCompat.Light.NoActionBar">
        <activity android:name=".MainActivity"
                  android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>

</manifest>
""")

    # MainActivity.java
    main_java = java_dir / "MainActivity.java"
    main_java.write_text(f"""\
package {PACKAGE_NAME};

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.MotionEvent;

public class MainActivity extends Activity {{
    static {{ System.loadLibrary("native-lib"); }}

    private boolean running = false;
    private Thread updateThread;

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        native_on_init(1080, 1920);
        startUpdateLoop();
    }}

    @Override
    protected void onPause() {{
        super.onPause();
        native_on_pause();
        stopUpdateLoop();
    }}

    @Override
    protected void onResume() {{
        super.onResume();
        native_on_resume();
        startUpdateLoop();
    }}

    @Override
    protected void onDestroy() {{
        super.onDestroy();
        stopUpdateLoop();
        native_on_final();
    }}

    private void startUpdateLoop() {{
        running = true;
        updateThread = new Thread(() -> {{
            while(running) {{
                native_on_update(1080, 1920);
            }}
        }});
        updateThread.start();
    }}

    private void stopUpdateLoop() {{
        running = false;
        if (updateThread != null) {{
            try {{ updateThread.join(); }} catch (InterruptedException e) {{}}
        }}
    }}

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {{
        int action = event.getActionMasked();
        String state = "";
        switch(action) {{
            case MotionEvent.ACTION_DOWN: state = "DOWN"; break;
            case MotionEvent.ACTION_UP: state = "UP"; break;
            case MotionEvent.ACTION_POINTER_DOWN: state = "MULTI_DOWN"; break;
            case MotionEvent.ACTION_POINTER_UP: state = "MULTI_UP"; break;
            case MotionEvent.ACTION_MOVE: state = "MOVE"; break;
            case MotionEvent.ACTION_CANCEL: state = "CANCEL"; break;
        }}
        native_on_event(state + ": x=" + event.getX() + " y=" + event.getY());
        return super.dispatchTouchEvent(event);
    }}

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {{
        native_on_event("KEY_DOWN: " + keyCode);
        return super.onKeyDown(keyCode, event);
    }}

    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {{
        native_on_event("KEY_UP: " + keyCode);
        return super.onKeyUp(keyCode, event);
    }}

    public native void native_on_init(int width, int height);
    public native void native_on_update(int width, int height);
    public native void native_on_event(String ev);
    public native void native_on_pause();
    public native void native_on_resume();
    public native void native_on_final();
}}
""")

    # CMakeLists.txt
    cmake_file = cpp_dir / "CMakeLists.txt"
    cmake_file.write_text("""\
cmake_minimum_required(VERSION 3.18.1)
project(native-lib)

add_library( native-lib SHARED native-lib.c )

find_library( log-lib log )

target_link_libraries( native-lib ${log-lib} GLESv3 )
""")

    # native-lib.c
    native_c = cpp_dir / "native-lib.c"
    native_c.write_text("""\
#include <GLES3/gl3.h>
#include <android/log.h>
#include <time.h>
#include <unistd.h>

#define LOG_TAG "native-lib"
#define TARGET_FPS 60

static int window_width = 0;
static int window_height = 0;
static struct timespec last_frame_time;

void on_init(int width, int height) {
    window_width = width;
    window_height = height;
    clock_gettime(CLOCK_MONOTONIC, &last_frame_time);
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_init called: width=%d height=%d", width, height);
}

void on_update(int width, int height) {
    if(width != window_width || height != window_height) {
        window_width = width;
        window_height = height;
        __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "Window resized: width=%d height=%d", width, height);
    }

    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    double elapsed = (now.tv_sec - last_frame_time.tv_sec) + (now.tv_nsec - last_frame_time.tv_nsec)/1e9;
    double frame_time = 1.0 / TARGET_FPS;
    if(elapsed < frame_time) {
        usleep((int)((frame_time - elapsed) * 1e6));
    }
    clock_gettime(CLOCK_MONOTONIC, &last_frame_time);

    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_update called");
}

void on_event(const char* ev) {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_event: %s", ev);
}

void on_pause() {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_pause called");
}

void on_resume() {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_resume called");
}

void on_final() {
    __android_log_print(ANDROID_LOG_INFO, LOG_TAG, "on_final called");
}

// JNI Bindings
#include <jni.h>

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1init(JNIEnv* env, jobject obj, jint w, jint h) { on_init(w,h); }
JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1update(JNIEnv* env, jobject obj, jint w, jint h) { on_update(w,h); }
JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1event(JNIEnv* env, jobject obj, jstring ev) {
    const char* cstr = (*env)->GetStringUTFChars(env, ev, 0);
    on_event(cstr);
    (*env)->ReleaseStringUTFChars(env, ev, cstr);
}
JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1pause(JNIEnv* env, jobject obj) { on_pause(); }
JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1resume(JNIEnv* env, jobject obj) { on_resume(); }
JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1final(JNIEnv* env, jobject obj) { on_final(); }
""")

# ---------------------------
# GRADLE HELPERS
# ---------------------------
def run_gradle_task(task, cwd=PROJECT_DIR):
    gradlew = PROJECT_DIR / "gradlew"
    cmd = f"./gradlew {task}" if gradlew.exists() else f"gradle {task}"
    run(cmd, cwd=cwd)

# ---------------------------
# MAIN SCRIPT
# ---------------------------
def generate_android_project():
    print(f"Generating Android GLES3 project '{PROJECT_NAME}' at {PROJECT_DIR}")
    PROJECT_DIR.mkdir(exist_ok=True)
    create_project_structure()

def main():
    generate_android_project()

    # Check system Gradle
    sys_gradle = get_system_gradle_version()
    if sys_gradle:
        print(f"Detected system Gradle version: {sys_gradle[0]}.{sys_gradle[1]}")
        if sys_gradle >= MIN_GRADLE_VERSION:
            print("Using system Gradle for project build")
        else:
            print(f"System Gradle too old. Minimum required: {MIN_GRADLE_VERSION}")
            print("Generating Gradle wrapper for project...")
            update_gradle_wrapper(PROJECT_DIR)
    else:
        print("No system Gradle detected, generating Gradle wrapper...")
        update_gradle_wrapper(PROJECT_DIR)

    print(f"Project ready at {PROJECT_DIR}")
    print("Running clean build and generating APK...")

    run_gradle_task("clean")
    run_gradle_task("assembleDebug")

    # Install and launch on device
    apk_path = APP_DIR / "build/outputs/apk/debug/app-debug.apk"
    print("Installing APK on connected device...")
    run(f"adb install -r {apk_path}")
    print("Launching app...")
    run(f'adb shell monkey -p {PACKAGE_NAME} -c android.intent.category.LAUNCHER 1')

    # Start logcat automatically
    print("Starting logcat for native logs...")
    run(f'adb logcat | grep native-lib')

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
import os
import sys
import subprocess
from pathlib import Path
from PIL import Image  # pip install pillow

# ---------------------------
# CONFIGURATION
# ---------------------------
PROJECT_NAME = "GLES3App"
PACKAGE_NAME = "com.example.gles3app"
MIN_GRADLE_VERSION = (8, 4)
ANDROID_SDK_ROOT = Path(os.environ.get("ANDROID_SDK_ROOT", "~/Android/Sdk")).expanduser()
ANDROID_NDK_HOME = Path(os.environ.get("ANDROID_NDK_HOME", ANDROID_SDK_ROOT / "ndk" / "25.2.9519653")).expanduser()
PROJECT_DIR = Path.cwd() / PROJECT_NAME
APP_DIR = PROJECT_DIR / "app"

# ---------------------------
# HELPERS
# ---------------------------
def run(cmd, cwd=None):
    print(f"> {cmd}")
    res = subprocess.run(cmd, shell=True, cwd=cwd)
    if res.returncode != 0:
        sys.exit(f"Command failed: {cmd}")

def get_system_gradle_version():
    try:
        out = subprocess.check_output(["gradle", "--version"], text=True)
        for line in out.splitlines():
            if line.startswith("Gradle "):
                ver = line.split()[1]
                major, minor, *_ = ver.split(".")
                return int(major), int(minor)
    except Exception:
        return None

def update_gradle_wrapper(project_dir, version="8.4"):
    run(f"gradle wrapper --gradle-version {version}", cwd=project_dir)

def create_launcher_icons(res_dir):
    """Create default 48x48 launcher icons as placeholders."""
    for size, folder in [(48, "mipmap-mdpi"), (72, "mipmap-hdpi"),
                         (96, "mipmap-xhdpi"), (144, "mipmap-xxhdpi"),
                         (192, "mipmap-xxxhdpi")]:
        path = res_dir / folder
        path.mkdir(parents=True, exist_ok=True)
        for icon_name in ["ic_launcher.png", "ic_launcher_round.png"]:
            img = Image.new("RGBA", (size, size), (255, 0, 0, 255))  # red square icon
            img.save(path / icon_name)

# ---------------------------
# PROJECT STRUCTURE
# ---------------------------
def create_project_structure():
    java_dir = APP_DIR / "src" / "main" / "java" / Path(*PACKAGE_NAME.split("."))
    java_dir.mkdir(parents=True, exist_ok=True)
    cpp_dir = APP_DIR / "src" / "main" / "cpp"
    cpp_dir.mkdir(parents=True, exist_ok=True)
    layout_dir = APP_DIR / "src" / "main" / "res" / "layout"
    layout_dir.mkdir(parents=True, exist_ok=True)
    values_dir = APP_DIR / "src" / "main" / "res" / "values"
    values_dir.mkdir(parents=True, exist_ok=True)
    res_dir = APP_DIR / "src" / "main" / "res"
    create_launcher_icons(res_dir)

    # settings.gradle
    (PROJECT_DIR / "settings.gradle").write_text(f'rootProject.name = "{PROJECT_NAME}"\ninclude(":app")\n')

    # gradle.properties
    (PROJECT_DIR / "gradle.properties").write_text(
        "android.useAndroidX=true\nandroid.enableJetifier=true\nandroid.suppressUnsupportedCompileSdk=34\n"
    )

    # build.gradle (root)
    (PROJECT_DIR / "build.gradle").write_text("""\
buildscript {
    repositories {
        google()
        mavenCentral()
    }
    dependencies {
        classpath "com.android.tools.build:gradle:8.1.0"
    }
}

allprojects {
    repositories {
        google()
        mavenCentral()
    }
}
""")

    # build.gradle (app)
    (APP_DIR / "build.gradle").write_text(f"""\
plugins {{
    id 'com.android.application'
}}

android {{
    namespace "{PACKAGE_NAME}"
    compileSdk 34

    defaultConfig {{
        applicationId "{PACKAGE_NAME}"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "1.0"

        externalNativeBuild {{
            cmake {{
                cppFlags ""
            }}
        }}

        ndk {{
            abiFilters "arm64-v8a", "armeabi-v7a", "x86_64"
        }}
    }}

    buildTypes {{
        release {{
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }}
    }}

    externalNativeBuild {{
        cmake {{
            path "src/main/cpp/CMakeLists.txt"
        }}
    }}

    compileOptions {{
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }}

    buildFeatures {{
        viewBinding true
    }}
}}

dependencies {{
    implementation 'androidx.appcompat:appcompat:1.6.1'
}}
""")

    # AndroidManifest.xml
    manifest = APP_DIR / "src" / "main" / "AndroidManifest.xml"
    manifest.write_text(f"""\
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:allowBackup="true"
        android:label="{PROJECT_NAME}"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.AppCompat.Light.NoActionBar">
        <activity android:name=".MainActivity"
                  android:exported="true">
        </activity>
    </application>
</manifest>
""")

    # MainActivity.java
    main_java = java_dir / "MainActivity.java"
    main_java.write_text(f"""\
package {PACKAGE_NAME};

import android.app.Activity;
import android.os.Bundle;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.MotionEvent;
import android.view.KeyEvent;

public class MainActivity extends Activity implements SurfaceHolder.Callback {{
    static {{ System.loadLibrary("native-lib"); }}
    SurfaceView surfaceView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        surfaceView = new SurfaceView(this);
        surfaceView.getHolder().addCallback(this);
        setContentView(surfaceView);
    }}

    @Override
    protected void onDestroy() {{
        super.onDestroy();
        native_on_final();
    }}

    @Override
    protected void onPause() {{
        super.onPause();
        native_on_pause();
    }}

    @Override
    protected void onResume() {{
        super.onResume();
        native_on_resume();
    }}

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {{
        native_on_event(event.getActionMasked(), event.getX(), event.getY());
        return super.dispatchTouchEvent(event);
    }}

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {{
        native_on_key_down(keyCode);
        return super.onKeyDown(keyCode, event);
    }}

    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {{
        native_on_key_up(keyCode);
        return super.onKeyUp(keyCode, event);
    }}

    @Override
    public void surfaceCreated(SurfaceHolder holder) {{
        native_on_init(holder.getSurface(), 1080, 1920);
    }}

    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {{
        native_on_update(width, height);
    }}

    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {{}}

    public native void native_on_init(Object surface, int width, int height);
    public native void native_on_update(int width, int height);
    public native void native_on_event(int action, float x, float y);
    public native void native_on_key_down(int key);
    public native void native_on_key_up(int key);
    public native void native_on_pause();
    public native void native_on_resume();
    public native void native_on_final();
}}
""")

    # CMakeLists.txt
    cpp_dir.joinpath("CMakeLists.txt").write_text("""\
cmake_minimum_required(VERSION 3.18.1)
project(native-lib)

add_library( native-lib SHARED native-lib.c )

find_library( log-lib log )
find_library( android-lib android )

target_link_libraries( native-lib ${log-lib} ${android-lib} GLESv3)
""")

    # native-lib.c
    cpp_dir.joinpath("native-lib.c").write_text("""\
#include <jni.h>
#include <android/log.h>
#include <android/native_window_jni.h>
#include <EGL/egl.h>
#include <GLES3/gl3.h>

static EGLDisplay display;
static EGLSurface surface;
static EGLContext context;

void swap_buffers() { eglSwapBuffers(display, surface); }

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1init
  (JNIEnv* env, jobject obj, jobject jsurface, jint width, jint height) {
    ANativeWindow* window = ANativeWindow_fromSurface(env, jsurface);
    display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    eglInitialize(display, NULL, NULL);

    EGLint config_attribs[] = {
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT_KHR,
        EGL_SURFACE_TYPE, EGL_WINDOW_BIT,
        EGL_BLUE_SIZE, 8,
        EGL_GREEN_SIZE, 8,
        EGL_RED_SIZE, 8,
        EGL_NONE
    };
    EGLConfig config;
    EGLint numConfigs;
    eglChooseConfig(display, config_attribs, &config, 1, &numConfigs);

    EGLint context_attribs[] = { EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE };
    context = eglCreateContext(display, config, EGL_NO_CONTEXT, context_attribs);

    surface = eglCreateWindowSurface(display, config, window, NULL);
    eglMakeCurrent(display, surface, surface, context);

    glViewport(0, 0, width, height);
    __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_init called: %d x %d", width, height);
}

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1update
  (JNIEnv* env, jobject obj, jint width, jint height) {
    glViewport(0, 0, width, height);
    glClearColor(0, 0, 1, 1); // blue background
    glClear(GL_COLOR_BUFFER_BIT);
    swap_buffers();
    __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_update called: %d x %d", width, height);
}

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1event
  (JNIEnv* env, jobject obj, jint action, jfloat x, jfloat y) {
    __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_event: action=%d x=%f y=%f", action, x, y);
}

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1key_1down
  (JNIEnv* env, jobject obj, jint key) {
    __android_log_print(ANDROID_LOG_INFO, "native-lib", "KEY_DOWN: %d", key);
}

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1key_1up
  (JNIEnv* env, jobject obj, jint key) {
    __android_log_print(ANDROID_LOG_INFO, "native-lib", "KEY_UP: %d", key);
}

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1pause
  (JNIEnv* env, jobject obj) { __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_pause called"); }

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1resume
  (JNIEnv* env, jobject obj) { __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_resume called"); }

JNIEXPORT void JNICALL Java_com_example_gles3app_MainActivity_native_1on_1final
  (JNIEnv* env, jobject obj) { __android_log_print(ANDROID_LOG_INFO, "native-lib", "on_final called"); }
""")

# ---------------------------
# GRADLE HELPERS
# ---------------------------
def run_gradle_task(task, cwd=PROJECT_DIR):
    gradlew = PROJECT_DIR / "gradlew"
    cmd = f"./gradlew {task}" if gradlew.exists() else f"gradle {task}"
    run(cmd, cwd=cwd)

# ---------------------------
# MAIN SCRIPT
# ---------------------------
def generate_android_project():
    print(f"Generating Android GLES3 project '{PROJECT_NAME}' at {PROJECT_DIR}")
    PROJECT_DIR.mkdir(exist_ok=True)
    create_project_structure()

def main():
    generate_android_project()

    # Check system Gradle
    sys_gradle = get_system_gradle_version()
    if sys_gradle:
        print(f"Detected system Gradle version: {sys_gradle[0]}.{sys_gradle[1]}")
        if sys_gradle >= MIN_GRADLE_VERSION:
            print("Using system Gradle for project build")
        else:
            print(f"System Gradle too old. Minimum required: {MIN_GRADLE_VERSION}")
            print("Generating Gradle wrapper for project...")
            update_gradle_wrapper(PROJECT_DIR)
    else:
        print("No system Gradle detected, generating Gradle wrapper...")
        update_gradle_wrapper(PROJECT_DIR)

    print(f"Project ready at {PROJECT_DIR}")
    print("Running clean build and generating APK...")
    
    run_gradle_task("clean")
    run_gradle_task("assembleDebug")

    apk_path = APP_DIR / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    print("Installing APK on connected device...")
    run(f"adb install -r {apk_path}")

    print("Launching app...")
    run(f"adb shell monkey -p {PACKAGE_NAME} -c android.intent.category.LAUNCHER 1")

    print("Starting logcat for native logs...")
    run(f"adb logcat | grep native-lib")

if __name__ == "__main__":
    main()
