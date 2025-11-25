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
