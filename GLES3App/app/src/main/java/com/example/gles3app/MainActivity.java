package com.example.gles3app;

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.MotionEvent;

public class MainActivity extends Activity {
    static { System.loadLibrary("native-lib"); }

    private boolean running = false;
    private Thread updateThread;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        native_on_init(1080, 1920);
        startUpdateLoop();
    }

    @Override
    protected void onPause() {
        super.onPause();
        native_on_pause();
        stopUpdateLoop();
    }

    @Override
    protected void onResume() {
        super.onResume();
        native_on_resume();
        startUpdateLoop();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        stopUpdateLoop();
        native_on_final();
    }

    private void startUpdateLoop() {
        running = true;
        updateThread = new Thread(() -> {
            while(running) {
                native_on_update(1080, 1920);
            }
        });
        updateThread.start();
    }

    private void stopUpdateLoop() {
        running = false;
        if (updateThread != null) {
            try { updateThread.join(); } catch (InterruptedException e) {}
        }
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        int action = event.getActionMasked();
        String state = "";
        switch(action) {
            case MotionEvent.ACTION_DOWN: state = "DOWN"; break;
            case MotionEvent.ACTION_UP: state = "UP"; break;
            case MotionEvent.ACTION_POINTER_DOWN: state = "MULTI_DOWN"; break;
            case MotionEvent.ACTION_POINTER_UP: state = "MULTI_UP"; break;
            case MotionEvent.ACTION_MOVE: state = "MOVE"; break;
            case MotionEvent.ACTION_CANCEL: state = "CANCEL"; break;
        }
        native_on_event(state + ": x=" + event.getX() + " y=" + event.getY());
        return super.dispatchTouchEvent(event);
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        native_on_event("KEY_DOWN: " + keyCode);
        return super.onKeyDown(keyCode, event);
    }

    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {
        native_on_event("KEY_UP: " + keyCode);
        return super.onKeyUp(keyCode, event);
    }

    public native void native_on_init(int width, int height);
    public native void native_on_update(int width, int height);
    public native void native_on_event(String ev);
    public native void native_on_pause();
    public native void native_on_resume();
    public native void native_on_final();
}
