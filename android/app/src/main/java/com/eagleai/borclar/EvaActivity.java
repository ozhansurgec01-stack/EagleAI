package com.eagleai.borclar;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.graphics.Color;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.*;
import java.util.Locale;
import java.util.ArrayList;
import java.net.URL;
import java.net.HttpURLConnection;
import java.io.*;
import org.json.JSONObject;
import org.json.JSONArray;

public class EvaActivity extends Activity {

    private final SessionHistory sessionHistory = new SessionHistory();
    private EvaHistoryStore historyStore;
    private TextToSpeech tts;
    private EvaNeuralVoice neural;
    private Button sesDurdur;
    private String aktifSesId = "";
    private long sesSayaci = 0;
    private boolean sesHazir = false;
    private boolean mesgul = false;
    private TextView durum, cevap;
    private EditText mesaj;
    private EvaRobotView avatar;
    private Button mikrofon, gonder;
    private static final String API =
        "https://eagleai-8p9b4.faable.link/api/sohbet";

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        historyStore = new EvaHistoryStore(this);
        historyStore.restore(sessionHistory);
        neural = new EvaNeuralVoice(this);

        getWindow().setFlags(1024, 1024);
        getWindow().setSoftInputMode(
            WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);

        LinearLayout ekran = new LinearLayout(this);
        ekran.setOrientation(1);
        ekran.setPadding(16, 16, 16, 16);
        ekran.setBackgroundColor(Color.rgb(5,12,26));

        Button geri = new Button(this);
        geri.setText("‹  EVA | EAGLE AI");
        geri.setOnClickListener(v -> finish());
        butonTasarim(geri, Color.rgb(15,30,50));


        LinearLayout ust = new LinearLayout(this);
        ust.addView(geri,
            new LinearLayout.LayoutParams(0,-2,1));

        Button ayar = new Button(this);
        ayar.setText("⚙");
        butonTasarim(ayar, Color.rgb(15,30,50));
        ayar.setOnClickListener(v -> erisimAyari());

        ayar.setContentDescription("EVA ses bağlantısı");
        ust.addView(ayar,
            new LinearLayout.LayoutParams(-2,-2));
        ekran.addView(ust);


        avatar = new EvaRobotView(this);
        ekran.addView(avatar,
            new LinearLayout.LayoutParams(-1, 0, 0.35f));

        durum = new TextView(this);
        durum.setText("● Dinlemeye hazır");
        durum.setTextColor(Color.CYAN);
        durum.setTextSize(18);
        durum.setGravity(Gravity.CENTER);
        ekran.addView(durum);

        cevap = new TextView(this);
        cevap.setTextColor(Color.WHITE);
        cevap.setTextSize(16);
        cevap.setPadding(12,16,12,16);
        cevap.setText(DeviceProfile.open(this).greeting());

        ScrollView scroll = new ScrollView(this);

        scroll.setFillViewport(true);
        scroll.setVerticalScrollBarEnabled(true);
        scroll.addView(cevap);
        ekran.addView(scroll,
            new LinearLayout.LayoutParams(-1, 0, 1f));

        mikrofon = new Button(this);
        mikrofon.setText("🎙 EVA ile konuş");
        butonTasarim(mikrofon, Color.rgb(12,65,85));

        LinearLayout kontroller = new LinearLayout(this);
        kontroller.addView(mikrofon,
            new LinearLayout.LayoutParams(0,-2,1));
        mikrofon.setOnClickListener(v -> dinle());

        sesDurdur = new Button(this);
        sesDurdur.setText("■ Sesi durdur");
        sesDurdur.setEnabled(false);
        sesDurdur.setOnClickListener(v -> sesiKes());
        butonTasarim(sesDurdur, Color.rgb(65,30,48));

        kontroller.addView(sesDurdur,
            new LinearLayout.LayoutParams(0,-2,1));
        ekran.addView(kontroller);

        LinearLayout satir = new LinearLayout(this);

        mesaj = new EditText(this);
        mesaj.setHint("Bana bir soru sor...");
        mesaj.setTextColor(Color.WHITE);
        mesaj.setHintTextColor(Color.LTGRAY);
        satir.addView(mesaj,
            new LinearLayout.LayoutParams(0,-2,1));

        gonder = new Button(this);
        gonder.setText("➤");
        butonTasarim(gonder, Color.rgb(12,65,85));
        satir.addView(gonder,
            new LinearLayout.LayoutParams(-2,-2));
        gonder.setOnClickListener(v -> {
            String soru = mesaj.getText().toString().trim();
            if (!soru.isEmpty() && !mesgul) {
                mesaj.setText("");
                sor(soru);
            }
        });

        ekran.addView(satir);
        setContentView(ekran);

        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int sonuc = tts.setLanguage(new Locale("tr","TR"));
                sesHazir = sonuc >= 0;
                tts.setPitch(1.05f);
                tts.setSpeechRate(0.95f);

                tts.setOnUtteranceProgressListener(
                    new UtteranceProgressListener() {
                    public void onStart(String id) {
                        runOnUiThread(() ->
                            {
                            if (!id.equals(aktifSesId) || isFinishing() || isDestroyed()) return;
                            durum.setText("● Telefonun Türkçe sesi konuşuyor...");
                            avatar.setState("speaking");
                        });
                    }
                    public void onDone(String id) {
                        runOnUiThread(() ->
                            {
                            if (!id.equals(aktifSesId) || isFinishing() || isDestroyed()) return;
                            sesiKes();
                        });
                    }
                    public void onError(String id) {
                        runOnUiThread(() ->
                            {
                            if (!id.equals(aktifSesId) || isFinishing() || isDestroyed()) return;
                            sesiKes();
                            durum.setText("● Ses hatası");
                        });
                    }
                });
            }
        });
    }


    private void butonTasarim(Button b, int renk) {
        android.graphics.drawable.GradientDrawable bg =
            new android.graphics.drawable.GradientDrawable();

        bg.setColor(renk);
        bg.setCornerRadius(22f);
        bg.setStroke(1, Color.rgb(42,76,105));

        b.setBackground(bg);
        b.setTextColor(Color.WHITE);
        b.setTextSize(14);
        b.setAllCaps(false);

        LinearLayout.LayoutParams lp =
            new LinearLayout.LayoutParams(-1,-2);
        lp.setMargins(0,5,0,5);
        b.setLayoutParams(lp);
    }

    private String cevapBicimle(String text) {
        text = text.replace("**", "").replace("__", "");
        text = text.replaceAll("(?m)^_([^\\n]+)_$", "$1");
        if (!text.contains("TAKIM|")) return text;

        StringBuilder out = new StringBuilder();

        for (String line : text.split("\\n")) {
            String temiz = line.trim();

            if (temiz.startsWith("TAKIM|")) {
                String[] f = temiz.split("\\|",-1);

                if (f.length < 11) {
                    out.append(line).append("\n");
                    continue;
                }
                if (f.length >= 11) {
                    out.append(f[1])
                       .append(".  ")
                       .append(f[2])
                       .append("  —  ")
                       .append(f[10])
                       .append(" puan\n");
                }
            } else {
                out.append(line).append("\n");
            }
        }

        return out.toString().trim();
    }


    private void erisimAyari() {
        EditText alan = new EditText(this);
        alan.setSingleLine(true);
        alan.setHint("EVA erişim anahtarı");
        alan.setInputType(129);

        new android.app.AlertDialog.Builder(this)
            .setTitle("EVA bulut bağlantısı")
            .setMessage("Neural ses için sunucu erişim anahtarı gerekir. Anahtar yoksa telefonun Türkçe sesi kullanılır.")
            .setView(alan)
            .setNegativeButton("İptal", null)
            .setPositiveButton("Kaydet", (d,w) -> {
                String token = alan.getText().toString().trim();
                if (token.isEmpty()) return;

                try {
                    EvaTokenStore.save(this, token);
                    Toast.makeText(this,
                        "Erişim anahtarı kaydedildi",
                        Toast.LENGTH_SHORT).show();
                } catch (Exception e) {
                    Toast.makeText(this,
                        "Anahtar kaydedilemedi",
                        Toast.LENGTH_SHORT).show();
                }
            }).show();
    }

    private void dinle() {
        if (mesgul) return;
        sesiKes();

        Intent i = new Intent(
            RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
            RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
        i.putExtra(RecognizerIntent.EXTRA_PROMPT,
            "EVA seni dinliyor...");

        try {
            durum.setText("● Dinliyor...");
            avatar.setState("listening");
            startActivityForResult(i, 2001);
        } catch (Exception e) {
            durum.setText("Ses tanıma kullanılamıyor");
            avatar.setState("idle");
        }
    }

    @Override
    protected void onActivityResult(int r, int c, Intent d) {
        super.onActivityResult(r,c,d);
        if (r == 2001) {
            durum.setText("● Dinlemeye hazır");
            avatar.setState("idle");
            if (c == RESULT_OK && d != null) {
                ArrayList<String> sonuc =
                    d.getStringArrayListExtra(
                        RecognizerIntent.EXTRA_RESULTS);
                if (sonuc != null && !sonuc.isEmpty()) {
                    sor(sonuc.get(0));
                }
            }
        }
    }

    private void sor(String soru) {
        if (mesgul) return;
        mesgul = true;
        mikrofon.setEnabled(false);
        gonder.setEnabled(false);

        sesiKes();
        durum.setText("● EVA düşünüyor...");
        avatar.setState("thinking");
        cevap.setText("Sen: " + soru + "\n\nEVA düşünüyor...");

        String local = historyStore.command(soru, sessionHistory);
        if (local == null) {
            local = DeviceProfile.open(this).reply(soru);
            if (local != null) {
                sessionHistory.record(sessionHistory.epoch(), "", "");
                historyStore.persist(sessionHistory);
            }
        }
        if (local != null) {
            cevap.setText("Sen: " + soru + "\n\nEVA: " + local);
            hazir();
            // Device-only profile values must not be sent to neural TTS.
            // Use the available local Turkish voice, if enabled.
            if (sesHazir && tts != null && tts.getVoice() != null
                    && !tts.getVoice().isNetworkConnectionRequired()) {
                String id = "eva_local_" + (++sesSayaci);
                aktifSesId = id;
                sesDurdur.setEnabled(true);
                cihazSesi(EvaSpeechText.duzenle(local), id, EvaVoicePolicy.Mode.LOCAL, "Yerel ses");
            }
            return;
        }

        final long epoch = sessionHistory.epoch();
        new Thread(() -> {
            HttpURLConnection con = null;
            try {
                con = (HttpURLConnection)
                    new URL(API).openConnection();

                con.setRequestMethod("POST");
                con.setConnectTimeout(20000);
                con.setReadTimeout(90000);
                con.setDoOutput(true);
                con.setRequestProperty(
                    "Content-Type", "application/json; charset=UTF-8");

                JSONObject veri = new JSONObject();
                veri.put("message", soru);
                veri.put("defer_images", true);
                String preference = DeviceProfile.open(this).preference();
                if (!preference.isEmpty()) veri.put("response_preference", preference);
                JSONArray history = new JSONArray();
                for (SessionHistory.Turn turn : sessionHistory.snapshot(epoch)) {
                    history.put(new JSONObject().put("role", "user").put("text", turn.question));
                    history.put(new JSONObject().put("role", "model").put("text", turn.answer));
                }
                veri.put("history", history);

                try (OutputStream os = con.getOutputStream()) {
                    os.write(veri.toString().getBytes("UTF-8"));
                }

                int status = con.getResponseCode();
                if (status < 200 || status >= 300) {
                    throw new IOException("HTTP " + status);
                }

                StringBuilder sb = new StringBuilder();

                try (BufferedReader br = new BufferedReader(
                    new InputStreamReader(
                        con.getInputStream(),"UTF-8"))) {
                    String line;
                    while ((line = br.readLine()) != null)
                        sb.append(line);
                }

                JSONObject json = new JSONObject(sb.toString());
                // A valid research abstention (ok=false) is still a reply,
                // not a connection error. Display the actual server message.
                Object answerValue = json.opt("answer");
                Object errorValue = json.opt("error");
                String yanit = EvaApiReply.message(
                    status, answerValue instanceof String ? (String) answerValue : null,
                    errorValue instanceof String ? (String) errorValue : null);

                final boolean auditedResearch = json.optJSONArray("research_claims") != null
                    || json.optJSONArray("research_causal_claims") != null;
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    sessionHistory.record(epoch, soru, yanit);
                    historyStore.persist(sessionHistory);
                    cevap.setText("Sen: " + soru + "\n\nEVA: " + cevapBicimle(yanit));
                    hazir();


                    ScrollView sv = (ScrollView) cevap.getParent();
                    sv.post(() -> sv.scrollTo(0, 0));
                    konus(yanit, auditedResearch);
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    sessionHistory.record(epoch, soru, "Bağlantı hatası");
                    historyStore.persist(sessionHistory);
                    cevap.setText("Bağlantı hatası: " + e.getMessage());
                    hazir();
                });
            } finally {
                if (con != null) con.disconnect();
            }
        }).start();
    }

    private void sesiKes() {
        aktifSesId = "";
        if (neural != null) neural.stop();
        if (tts != null) tts.stop();
        sesDurdur.setEnabled(false);
        if (!mesgul) {
            avatar.setState("idle");
            durum.setText("● Dinlemeye hazır");
        }
    }

    private void konus(String yanit, boolean auditedResearch) {
        sesiKes();

        String temiz = EvaSpeechText.duzenle(yanit, auditedResearch);

        if (temiz.isEmpty()) return;

        int limit = Math.min(4000,
            TextToSpeech.getMaxSpeechInputLength());

        final String ses = temiz.length() > limit
            ? temiz.substring(0, limit) : temiz;

        final String id = "eva_" + (++sesSayaci);
        aktifSesId = id;

        sesDurdur.setEnabled(true);
        durum.setText("● EVA ses hazırlıyor...");
        avatar.setState("thinking");

        EvaVoicePolicy.Mode mode = EvaVoicePolicy.initial(!EvaTokenStore.load(this).isEmpty(), sesHazir);
        if (mode != EvaVoicePolicy.Mode.CLOUD) {
            cihazSesi(ses, id, mode, "Neural anahtar kayıtlı değil");
            return;
        }

        neural.speak(ses,
            () -> {
                if (!id.equals(aktifSesId) || isFinishing() || isDestroyed()) return;
                durum.setText("● Emel Neural konuşuyor...");
                avatar.setState("speaking");
            },
            () -> { if (id.equals(aktifSesId)) sesiKes(); },
            hata -> cihazSesi(ses, id, EvaVoicePolicy.afterCloudFailure(sesHazir), "Neural ses kullanılamadı")
        );
    }

    private void cihazSesi(String ses, String id, EvaVoicePolicy.Mode mode, String neden) {
        if (!id.equals(aktifSesId) || isFinishing() || isDestroyed()) return;
        if (mode != EvaVoicePolicy.Mode.LOCAL || !sesHazir || tts == null) {
            sesiKes();
            durum.setText("● " + neden + "; cihazın Türkçe sesi hazır değil");
            return;
        }
        // Keep the same utterance identity so stop/onDone/onError remain safe.
        durum.setText("● Telefonun Türkçe sesi hazırlanıyor...");
        avatar.setState("thinking");
        int sonuc = tts.speak(ses, TextToSpeech.QUEUE_FLUSH, null, id);
        if (sonuc == TextToSpeech.ERROR) {
            sesiKes();
            durum.setText("● Telefonun Türkçe sesi başlatılamadı");
        }
    }

    private void hazir() {
        mesgul = false;
        mikrofon.setEnabled(true);
        gonder.setEnabled(true);
        avatar.setState("idle");
        durum.setText("● Dinlemeye hazır");
    }

    @Override
    protected void onStop() {
        sesiKes();
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        sesiKes();
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        super.onDestroy();
    }
}

