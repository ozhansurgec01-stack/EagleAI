package com.eagleai.borclar;

import android.content.Context;
import android.content.SharedPreferences;

/** Local app sandbox storage; preferences are excluded from Android backup. */
final class DeviceProfile {
    private DeviceProfile() {}
    static ProfileMemory open(Context context) {
        SharedPreferences prefs=context.getApplicationContext().getSharedPreferences("eagle_profile_v1",Context.MODE_PRIVATE);
        return new ProfileMemory(new ProfileMemory.Store() {
            public String get(String key) { return prefs.getString(key,""); }
            public boolean put(String key,String value) { return prefs.edit().putString(key,value).commit(); }
            public boolean remove(String key) { return prefs.edit().remove(key).commit(); }
            public boolean clear() { return prefs.edit().clear().commit(); }
        });
    }
}
