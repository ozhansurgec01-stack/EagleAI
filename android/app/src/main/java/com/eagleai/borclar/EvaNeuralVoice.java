package com.eagleai.borclar;

import android.app.Activity;
import android.media.MediaPlayer;
import java.io.*;
import java.net.*;
import org.json.JSONObject;

public class EvaNeuralVoice {

    private final Activity activity;
    private MediaPlayer player;
    private File audio;
    private int generation = 0;

    private static final String API =
        "https://eagleai-8p9b4.faable.link/api/eva/ses";

    public EvaNeuralVoice(Activity activity) {
        this.activity = activity;
    }

    public void stop() {
        generation++;

        if (player != null) {
            player.release();
            player = null;
        }

        if (audio != null) {
            audio.delete();
            audio = null;
        }
    }

    public void speak(String text, Runnable started,
                      Runnable finished, java.util.function.Consumer<String> fallback) {

        stop();
        final int token = generation;

        new Thread(() -> {
            HttpURLConnection con = null;
            File temp = null;

            try {
                con = (HttpURLConnection)
                    new URL(API).openConnection();

                con.setRequestMethod("POST");

                String tokenValue = EvaTokenStore.load(activity);

                if (tokenValue.isEmpty())
                    throw new IOException("EVA erisim anahtari eksik");

                con.setRequestProperty(
                    "Authorization", "Bearer " + tokenValue);

                con.setConnectTimeout(10000);
                con.setReadTimeout(35000);
                con.setDoOutput(true);
                con.setRequestProperty(
                    "Content-Type", "application/json");

                JSONObject json = new JSONObject();
                json.put("text", text);

                try (OutputStream out = con.getOutputStream()) {
                    out.write(json.toString().getBytes("UTF-8"));
                }

                if (con.getResponseCode() != 200)
                    throw new IOException("Ses API HTTP " + con.getResponseCode());

                String type = con.getContentType();

                if (type == null || !type.startsWith("audio/"))
                    throw new IOException("Gecersiz ses formati: " + type);

                temp = File.createTempFile(
                    "eva_voice_", ".mp3", activity.getCacheDir());

                try (InputStream in = con.getInputStream();
                     FileOutputStream out = new FileOutputStream(temp)) {

                    byte[] buffer = new byte[8192];
                    int n;
                    long total = 0;

                    while ((n = in.read(buffer)) != -1) {
                        total += n;

                        if (total > 8 * 1024 * 1024)
                            throw new IOException("Ses cok buyuk");

                        out.write(buffer, 0, n);
                    }
                }

                final File ready = temp;

                activity.runOnUiThread(() -> {

                    if (token != generation ||
                        activity.isFinishing() ||
                        activity.isDestroyed()) {
                        ready.delete();
                        return;
                    }

                    try {
                        audio = ready;
                        player = new MediaPlayer();
                        player.setDataSource(ready.getAbsolutePath());

                        player.setOnPreparedListener(mp -> {
                            if (token != generation) return;
                            mp.start();
                            started.run();
                        });

                        player.setOnCompletionListener(mp -> {
                            if (token != generation || mp != player) return;
                            stop();
                            finished.run();
                        });

                        player.setOnErrorListener((mp, w, e) -> {
                            if (token != generation || mp != player) return true;
                            stop();
                            fallback.accept("MP3 oynatma hatasi: " + w + "/" + e);
                            return true;
                        });

                        player.prepareAsync();

                    } catch (Exception e) {
                        stop();
                        fallback.accept("MP3 hazirlama: " + e.getClass().getSimpleName());
                    }
                });

            } catch (Exception e) {
                if (temp != null) temp.delete();

                activity.runOnUiThread(() -> {
                    if (token == generation &&
                        !activity.isFinishing() &&
                        !activity.isDestroyed())
                        fallback.accept(e instanceof IOException
                            ? e.getMessage()
                            : e.getClass().getSimpleName());
                });

            } finally {
                if (con != null) con.disconnect();
            }

        }).start();
    }
}
