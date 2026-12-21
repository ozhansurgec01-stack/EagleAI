package com.eagleai.borclar;

/** Cloud authentication stays mandatory; local Turkish TTS is a separate fallback. */
final class EvaVoicePolicy {
    enum Mode { CLOUD, LOCAL, UNAVAILABLE }
    private EvaVoicePolicy() {}
    static Mode initial(boolean hasToken, boolean localReady) {
        return hasToken ? Mode.CLOUD : afterCloudFailure(localReady);
    }
    static Mode afterCloudFailure(boolean localReady) {
        return localReady ? Mode.LOCAL : Mode.UNAVAILABLE;
    }
}
