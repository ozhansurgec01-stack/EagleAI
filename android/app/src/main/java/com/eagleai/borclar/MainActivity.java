package com.eagleai.borclar;

import android.text.Spannable;
import android.text.SpannableStringBuilder;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.text.style.BackgroundColorSpan;
import android.text.style.TypefaceSpan;
import android.text.Spanned;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import android.app.Activity;
import android.Manifest;
import android.content.pm.PackageManager;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import java.util.Locale;
import java.util.Set;
import android.content.Intent;
import android.app.AlertDialog;
import android.os.Bundle;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.widget.PopupMenu;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ImageView;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import android.util.Base64;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.io.File;
import java.io.FileOutputStream;
import androidx.core.content.FileProvider;

public class MainActivity extends Activity {

    private static final String API_URL =
            "https://eagleai-8p9b4.faable.link/api/sohbet";

    private static final String MEMORY_URL =
            "https://eagleai-8p9b4.faable.link/api/hafiza";

    private static final int PROJE_ZIP_KAYDET = 8741;
    private JSONObject bekleyenProjeDosyalari;
    private String bekleyenProjeAdi = "eagle_project";


    private LinearLayout mesajAlani;
    private EditText mesajKutusu;
    private Uri secilenDosyaUri;
    private LinearLayout onizlemeAlani;
    private ImageView onizlemeResmi;
    private ScrollView kaydirma;

    private final SessionHistory gecmis = new SessionHistory();

    private final ExecutorService executor =
            Executors.newSingleThreadExecutor();

    private final ExecutorService gorselExecutor =
            Executors.newSingleThreadExecutor();

    private long sonMesajZamani = 0;

    private TextToSpeech konusmaMotoru;
    private boolean sesAcik = true;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // Açık tema: şampanya altın durum çubuğu, açık gezinme çubuğu
        getWindow().setStatusBarColor(Color.rgb(232, 213, 163));
        getWindow().setNavigationBarColor(Color.rgb(250, 249, 246));
        getWindow().getDecorView().setSystemUiVisibility(
                getWindow().getDecorView().getSystemUiVisibility()
                        | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                        | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        );

        arayuzOlustur();
        sesMotoruBaslat();
    }

    private void arayuzOlustur() {

        LinearLayout ana = new LinearLayout(this);
        ana.setOrientation(LinearLayout.VERTICAL);
        ana.setBackgroundColor(Color.rgb(250, 249, 246));

          // ===== MODERN EAGLE-AI ÜST BAŞLIK =====
        LinearLayout ustBar = new LinearLayout(this);
        ustBar.setOrientation(LinearLayout.HORIZONTAL);
        ustBar.setGravity(Gravity.CENTER_VERTICAL);
        ustBar.setPadding(10, 10, 12, 10);
        ustBar.setBackground(yuvarlakArkaPlan(
                Color.rgb(232, 213, 163),
                Color.rgb(224, 198, 132),
                0
        ));

        Button menuBtn = new Button(this);
        menuBtn.setText("☰");
        menuBtn.setTextSize(25);
        menuBtn.setTextColor(Color.rgb(42, 48, 59));
        menuBtn.setAllCaps(false);
        menuBtn.setGravity(Gravity.CENTER);
        menuBtn.setPadding(0, 0, 0, 0);
        menuBtn.setBackground(yuvarlakArkaPlan(
                Color.rgb(211, 183, 122),
                Color.rgb(184, 151, 87),
                24
        ));

        ustBar.addView(menuBtn, new LinearLayout.LayoutParams(48, 48));

        TextView kartalLogo = new TextView(this);
        kartalLogo.setText("🦅");
        kartalLogo.setTextSize(40);
        kartalLogo.setGravity(Gravity.CENTER);
        kartalLogo.setShadowLayer(
                8f, 0f, 0f, Color.rgb(157, 126, 67)
        );

        LinearLayout.LayoutParams logoLp =
                new LinearLayout.LayoutParams(52, 56);
        logoLp.setMargins(8, 0, 4, 0);
        ustBar.addView(kartalLogo, logoLp);

        LinearLayout baslikAlani = new LinearLayout(this);
        baslikAlani.setOrientation(LinearLayout.VERTICAL);
        baslikAlani.setGravity(Gravity.CENTER_VERTICAL);

        TextView baslik = new TextView(this);
        baslik.setText("EAGLE-AI");
        baslik.setTextSize(23);
        baslik.setTypeface(
                Typeface.create("sans-serif", Typeface.BOLD)
        );
        baslik.setTextColor(Color.rgb(42, 48, 59));

        TextView altBaslik = new TextView(this);
        altBaslik.setText("Her zaman yanınızda...");
        altBaslik.setTextSize(11);
        altBaslik.setTextColor(Color.rgb(105, 86, 54));

        baslikAlani.addView(baslik);
        baslikAlani.addView(altBaslik);

        ustBar.addView(
                baslikAlani,
                new LinearLayout.LayoutParams(
                        0,
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        1
                )
        );

        Button sesBtn = new Button(this);
        sesBtn.setText(sesAcik ? "🔊" : "🔇");
        sesBtn.setTextSize(19);
        sesBtn.setTextColor(Color.rgb(42, 48, 59));
        sesBtn.setAllCaps(false);
        sesBtn.setPadding(0, 0, 0, 0);
        sesBtn.setBackground(yuvarlakArkaPlan(
                Color.rgb(211, 183, 122),
                Color.rgb(184, 151, 87),
                24
        ));

        ustBar.addView(sesBtn, new LinearLayout.LayoutParams(46, 46));

        sesBtn.setOnClickListener(v -> {
            sesAcik = !sesAcik;

            if (!sesAcik && konusmaMotoru != null) {
                konusmaMotoru.stop();
            }

            sesBtn.setText(sesAcik ? "🔊" : "🔇");

            Toast.makeText(
                    this,
                    sesAcik ? "🔊 Sesli cevap açık" : "🔇 Sesli cevap kapalı",
                    Toast.LENGTH_SHORT
            ).show();
        });

        ana.addView(ustBar);

        kaydirma = new ScrollView(this);

        mesajAlani = new LinearLayout(this);
        mesajAlani.setOrientation(LinearLayout.VERTICAL);
        mesajAlani.setPadding(16, 16, 16, 16);

        mesajAlani.addView(mesajOlustur(
                "🦅 " + DeviceProfile.open(this).greeting()
        ));

        gecmisiYukle();

        kaydirma.addView(mesajAlani);

        FrameLayout sohbetCer = new FrameLayout(this);
        sohbetCer.addView(
                kaydirma,
                new FrameLayout.LayoutParams(
                        FrameLayout.LayoutParams.MATCH_PARENT,
                        FrameLayout.LayoutParams.MATCH_PARENT
                )
        );

        Button altaGit = new Button(this);
        altaGit.setText("↓");
        altaGit.setTextSize(24);
        altaGit.setTextColor(Color.WHITE);
        altaGit.setAllCaps(false);
        altaGit.setGravity(Gravity.CENTER);
        altaGit.setPadding(0, 0, 0, 0);
        altaGit.setBackground(yuvarlakArkaPlan(
                Color.rgb(42, 58, 72),
                Color.rgb(42, 58, 72),
                28
        ));
        altaGit.setElevation(10f);
        altaGit.setVisibility(View.GONE);

        int altaGitBoyut = (int) (56 * getResources().getDisplayMetrics().density);
        int altaGitBosluk = (int) (16 * getResources().getDisplayMetrics().density);
        FrameLayout.LayoutParams altaGitParams = new FrameLayout.LayoutParams(
                altaGitBoyut,
                altaGitBoyut,
                Gravity.BOTTOM | Gravity.END
        );
        altaGitParams.setMargins(0, 0, altaGitBosluk, altaGitBosluk);
        sohbetCer.addView(altaGit, altaGitParams);

        kaydirma.setOnScrollChangeListener(
                (View v, int scrollX, int scrollY, int oldScrollX, int oldScrollY) -> {
                    View icerik = kaydirma.getChildAt(0);
                    if (icerik == null ||
                            icerik.getHeight() <= kaydirma.getHeight() + 20) {
                        altaGit.setVisibility(View.GONE);
                        return;
                    }

                    boolean enAltta = scrollY + kaydirma.getHeight()
                            >= icerik.getHeight() - 40;
                    altaGit.setVisibility(enAltta ? View.GONE : View.VISIBLE);
                }
        );

        altaGit.setOnClickListener(v -> kaydirma.post(() -> {
            kaydirma.fullScroll(View.FOCUS_DOWN);
            altaGit.setVisibility(View.GONE);
        }));

        ana.addView(
                sohbetCer,
                new LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        0,
                        1
                )
        );

        // ===== MODERN EAGLE-AI MESAJ KUTUSU =====

        LinearLayout alt = new LinearLayout(this);
        alt.setOrientation(LinearLayout.HORIZONTAL);
        alt.setGravity(Gravity.CENTER_VERTICAL);
        alt.setPadding(8, 7, 8, 7);
        alt.setBackground(yuvarlakArkaPlan(
                Color.rgb(244, 242, 235),
                Color.rgb(222, 213, 193),
                24
        ));
        alt.setElevation(8f);

        // 📎 Dosya butonu
          // 📎 DOSYA BUTONU
          Button dosya = new Button(this);
          dosya.setText("+");
          dosya.setTextSize(24);
          dosya.setTextColor(Color.rgb(42, 58, 72));
          dosya.setAllCaps(false);
          dosya.setGravity(Gravity.CENTER);
          dosya.setBackground(yuvarlakArkaPlan(Color.rgb(226, 234, 239), Color.rgb(194, 211, 221), 18));
          dosya.setPadding(0, 0, 0, 0);

          LinearLayout.LayoutParams dosyaLp =
                  new LinearLayout.LayoutParams(46, 46);
          dosyaLp.setMargins(0, 0, 6, 0);

          alt.addView(dosya, dosyaLp);

        // ✍️ Mesaj yazma alanı
        mesajKutusu = new EditText(this);
        mesajKutusu.setHint("Mesajını yaz...");
        mesajKutusu.setTextSize(16);
        mesajKutusu.setSingleLine(false);
        mesajKutusu.setMinLines(1);
        mesajKutusu.setMaxLines(30);
        mesajKutusu.setGravity(Gravity.TOP | Gravity.START);
        mesajKutusu.setPadding(14, 10, 14, 10);
        mesajKutusu.setTextColor(Color.rgb(35, 48, 64));
        mesajKutusu.setHintTextColor(Color.rgb(125, 137, 148));
        mesajKutusu.setBackground(yuvarlakArkaPlan(
                Color.rgb(255, 255, 255),
                Color.rgb(211, 222, 231),
                20
        ));
        mesajKutusu.setVerticalScrollBarEnabled(false);
        mesajKutusu.setHorizontallyScrolling(false);
        mesajKutusu.setScrollBarStyle(View.SCROLLBARS_INSIDE_INSET);
        mesajKutusu.setInputType(
                android.text.InputType.TYPE_CLASS_TEXT |
                android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE |
                android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        );

        LinearLayout.LayoutParams mesajLp =
                new LinearLayout.LayoutParams(
                        0,
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        1
                );

        mesajLp.setMargins(4, 0, 6, 0);



        alt.addView(mesajKutusu, mesajLp);

        // 🎤 Mikrofon butonu
        Button mikrofon = new Button(this);
        mikrofon.setText("🎤");
        mikrofon.setTextSize(22);
        mikrofon.setTextColor(Color.WHITE);
        mikrofon.setAllCaps(false);
        mikrofon.setGravity(Gravity.CENTER);
        mikrofon.setBackground(yuvarlakArkaPlan(Color.rgb(226, 234, 239), Color.rgb(194, 211, 221), 18));
        mikrofon.setPadding(0, 0, 0, 0);

        LinearLayout.LayoutParams mikrofonLp =
                new LinearLayout.LayoutParams(46, 46);
        mikrofonLp.setMargins(0, 0, 6, 0);

        alt.addView(mikrofon, mikrofonLp);

        // ➤ Gönder butonu
        Button gonder = new Button(this);
        gonder.setText("▲");
        gonder.setTextSize(22);
        gonder.setTextColor(Color.WHITE);
        gonder.setAllCaps(false);
        gonder.setGravity(Gravity.CENTER);
        gonder.setPadding(0, 0, 0, 0);
        gonder.setBackground(yuvarlakArkaPlan(Color.rgb(48, 111, 130), Color.rgb(34, 88, 108), 18));

        LinearLayout.LayoutParams gonderLp =
                new LinearLayout.LayoutParams(48, 48);

        alt.addView(gonder, gonderLp);


        // 🖼️ RESİM ÖNİZLEME ÇUBUĞU (gönderilmeden önce)
        onizlemeAlani = new LinearLayout(this);
        onizlemeAlani.setOrientation(LinearLayout.HORIZONTAL);
        onizlemeAlani.setGravity(Gravity.CENTER_VERTICAL);
        onizlemeAlani.setPadding(12, 8, 12, 8);
        onizlemeAlani.setBackground(yuvarlakArkaPlan(Color.rgb(244, 247, 250), Color.rgb(211, 222, 232), 16));
        onizlemeAlani.setVisibility(View.GONE);

        onizlemeResmi = new ImageView(this);
        onizlemeResmi.setScaleType(ImageView.ScaleType.CENTER_CROP);
        LinearLayout.LayoutParams onizlemeResimLp =
                new LinearLayout.LayoutParams(70, 70);
        onizlemeResimLp.setMargins(0, 0, 12, 0);
        onizlemeAlani.addView(onizlemeResmi, onizlemeResimLp);

        TextView onizlemeYazi = new TextView(this);
        onizlemeYazi.setText("📷 Fotoğraf eklendi");
        onizlemeYazi.setTextColor(Color.rgb(42, 55, 70));
        LinearLayout.LayoutParams onizlemeYaziLp =
                new LinearLayout.LayoutParams(
                        0,
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        1
                );
        onizlemeAlani.addView(onizlemeYazi, onizlemeYaziLp);

        Button onizlemeKaldir = new Button(this);
        onizlemeKaldir.setText("✕");
        onizlemeKaldir.setTextColor(Color.WHITE);
        onizlemeKaldir.setBackground(yuvarlakArkaPlan(Color.rgb(145, 61, 69), Color.rgb(190, 105, 110), 14));
        onizlemeKaldir.setAllCaps(false);
        LinearLayout.LayoutParams onizlemeKaldirLp =
                new LinearLayout.LayoutParams(48, 48);
        onizlemeKaldir.setOnClickListener(v -> {
            secilenDosyaUri = null;
            onizlemeAlani.setVisibility(View.GONE);
        });
        onizlemeAlani.addView(onizlemeKaldir, onizlemeKaldirLp);

        ana.addView(onizlemeAlani);

        ana.addView(alt);

        dosya.setOnClickListener(v -> dosyaSec());

        mikrofon.setOnClickListener(v -> sesiMetneCevir());

        gonder.setOnClickListener(v -> mesajGonder());

        menuBtn.setOnClickListener(v -> {
            PopupMenu popup = new PopupMenu(this, menuBtn);
            popup.getMenu().add("🧠 Hafıza");
            popup.getMenu().add("➕ Hafızaya Ekle");
            popup.getMenu().add("🗑️ Hafızadan Çıkar");
            popup.getMenu().add("❓ Yardım");
            popup.getMenu().add("🆕 Yeni");
              popup.getMenu().add("🕘 Son Sohbetler");
            popup.getMenu().add("🗑️ Temizle");
            popup.getMenu().add("👩 EVA Asistan");
            popup.getMenu().add("🔊 Ses Seç");
            popup.getMenu().add(sesAcik ? "🔇 Sesi Kapat" : "🔊 Sesi Aç");

            popup.setOnMenuItemClickListener(item -> {
                String secim = item.getTitle().toString();

                if (secim.equals("👩 EVA Asistan")) {
                    startActivity(new Intent(this, EvaActivity.class));
                } else if (secim.equals("🧠 Hafıza")) {
                    yerelMesajEkle("🧠 Eagle-AI hafızası yükleniyor...");

                    executor.execute(() -> {
                        String sonuc = hafizaIstek();
                        final String cevapFinal = sonuc;

                        runOnUiThread(() -> {
                            mesajAlani.addView(
                                    mesajOlustur(
                                            "🧠 EAGLE-AI HAFIZA\n\n" +
                                            cevapFinal
                                    )
                            );

                            kaydirma.post(() ->
                                    kaydirma.fullScroll(View.FOCUS_DOWN)
                            );
                        });
                    });
                } else if (secim.equals("➕ Hafızaya Ekle")) {
                    hafizayaEkleDialogGoster();
                } else if (secim.equals("🗑️ Hafızadan Çıkar")) {
                    hafizadanCikarDialogGoster();
                } else if (secim.contains("Yardım")) {
                    yerelMesajEkle(
                            "❓ YARDIM\n\n" +
                            "• Normal soru sor\n" +
                            "• Kod iste\n" +
                            "• Hata çıktısı gönder\n" +
                            "• Termux komutu iste\n\n" +
                            "Eagle-AI mümkün olduğunca doğrudan çalışabilir çözüm üretir."
                    );
                } else if (secim.contains("Son Sohbetler")) {
                      startActivity(new Intent(this, SohbetlerActivity.class));
                  } else if (secim.contains("Yeni")) {
                      yeniSohbet();
                  } else if (secim.contains("Temizle")) {
                      gecmisiTemizle();
                } else if (secim.contains("Ses Seç")) {
                    sesSecimMenusuGoster();
                } else if (secim.contains("Sesi Kapat") || secim.contains("Sesi Aç")) {
                    sesAcik = !sesAcik;
                    if (!sesAcik && konusmaMotoru != null) {
                        konusmaMotoru.stop();
                    }
                    Toast.makeText(
                            this,
                            sesAcik ? "🔊 Sesli cevap açık" : "🔇 Sesli cevap kapalı",
                            Toast.LENGTH_SHORT
                    ).show();
                }

                return true;
            });

            popup.show();
        });

        setContentView(ana);
    }

    private void mesajGonder() {
        android.util.Log.d("EAGLE_MIC", "mesajGonder() çağrıldı");

        final String mesaj =
                mesajKutusu.getText().toString().trim();

        if (mesaj.isEmpty() && secilenDosyaUri == null) {
            return;
        }

        sonMesajZamani = System.currentTimeMillis();

        // Explicit device-only preferences never enter API history or the
        // ordinary stored conversation transcript, so deletion has no copies.
        if (secilenDosyaUri == null) {
            String local = DeviceProfile.open(this).reply(mesaj);
            if (local != null) {
                mesajAlani.addView(mesajOlustur("Sen: " + mesaj));
                mesajAlani.addView(mesajOlustur(local));
                mesajKutusu.setText("");
                gecmis.record(gecmis.epoch(), "", "");
                kaydirma.post(() -> kaydirma.fullScroll(View.FOCUS_DOWN));
                return;
            }
        }

        LinearLayout kullaniciMesaji = mesajOlustur("Sen: " + mesaj);

        if (secilenDosyaUri != null) {
            try {
                ImageView gonderilenResim = new ImageView(this);
                gonderilenResim.setImageURI(secilenDosyaUri);
                gonderilenResim.setAdjustViewBounds(true);
                gonderilenResim.setScaleType(ImageView.ScaleType.FIT_CENTER);

                int resimYukseklik = (int) (
                        240 * getResources().getDisplayMetrics().density
                );

                LinearLayout.LayoutParams resimLp =
                        new LinearLayout.LayoutParams(
                                LinearLayout.LayoutParams.MATCH_PARENT,
                                resimYukseklik
                        );

                resimLp.setMargins(0, 0, 0, 12);
                kullaniciMesaji.addView(gonderilenResim, 0, resimLp);

            } catch (Exception exc) {
                android.util.Log.e(
                        "EAGLE_IMAGE",
                        "Mesaj resmi gösterilemedi: " + exc.getMessage()
                );
            }
        }

        mesajAlani.addView(kullaniciMesaji);
        final Uri gonderilecekResim = secilenDosyaUri;
        secilenDosyaUri = null;
        onizlemeAlani.setVisibility(View.GONE);
        gecmiseKaydet("Sen: " + mesaj);
          sohbeteMesajEkle("Sen: " + mesaj, null, null, null, null, gonderilecekResim != null);
        mesajKutusu.setText("");

        final LinearLayout durum = mesajOlustur(
                "🤖 Eagle-AI düşünüyor..."
        );

        mesajAlani.addView(durum);

        kaydirma.post(() ->
                kaydirma.fullScroll(View.FOCUS_DOWN)
        );

        final long contextEpoch = gecmis.epoch();
        executor.execute(() -> {
            ApiCevap apiCevap = geminiIstek(mesaj, gonderilecekResim, contextEpoch);
            if (apiCevap == null) {
                apiCevap = new ApiCevap();
                apiCevap.answer =
                        "❌ Eagle-AI API bağlantısı kurulamadı.\\n\\n" +
                        "Telefonun aynı Wi-Fi ağında olduğundan " +
                        "ve Termux'taki eagle_api.py sunucusunun çalıştığından emin ol.";
            }
            final JSONObject arastirma = apiCevap.research;
            final String cevapFinal = apiCevap.answer;
            gecmis.record(contextEpoch, gonderilecekResim == null ? mesaj : "", cevapFinal);
            final String cevapGosterim = cevapFinal.replaceAll(
                    "(?i)\\s*\\|?\\s*Görsel\\s*:\\s*https://upload\\.wikimedia\\.org/[^\\s|<>\"']+",
                    ""
            ).replaceAll("[ \\t]+\\|[ \\t]*$", "").trim();
            final JSONArray medyaOnerileri = apiCevap.mediaItems;
            final JSONArray kodBulgulari = apiCevap.codeFindings;
            final JSONArray medyaGorselleri = apiCevap.mediaImages;
            final boolean yerGalerisi = apiCevap.placeGallery;
            final boolean gorsellerBekliyor = apiCevap.imagesPending;
            final boolean medyaSorusu = apiCevap.mediaQuery;
            final boolean bitcoinFiyati = apiCevap.bitcoinPrice;
            final String bitcoinUsd = apiCevap.bitcoinUsd;
            final String bitcoinUpdatedAt = apiCevap.bitcoinUpdatedAt;
            final JSONObject finansVerisi = apiCevap.financeData;
            final String finansalHesaplamaTuru = apiCevap.financialCalculation;
            final JSONObject projeDosyalari = apiCevap.projectFiles;
            final String projeAdi = apiCevap.projectName;

            runOnUiThread(() -> {
                if (gecmis.epoch() != contextEpoch) return;
                mesajAlani.removeView(durum);

                LinearLayout cevapKarti = arastirma != null
                        ? mesajOlustur(arastirmaMetni(cevapGosterim, arastirma), null, true)
                        : sonucKartiOlustur(
                        arastirmaMetni(cevapGosterim, arastirma), kodBulgulari, bitcoinFiyati,
                        bitcoinUsd, bitcoinUpdatedAt, finansVerisi,
                        finansalHesaplamaTuru
                );
                arastirmaKartlariEkle(cevapKarti, arastirma);
                mesajAlani.addView(cevapKarti);

                if (projeDosyalari != null && projeDosyalari.length() > 0) {
                    projeZipIndirmeButonuEkle(
                            cevapKarti, projeDosyalari, projeAdi
                    );
                }

                // Yanıtı ÖNCE kalıcı kayda yaz. Görsel iş parçacıkları bu kayda
                // mesaj_id ile bağlanır; sıralama artık yarış durumu yaratmaz.
                final String mesajId = java.util.UUID.randomUUID().toString();
                final boolean medyaGorselleriGosterilecek =
                        gonderilecekResim == null
                                && (medyaOnerileri == null
                                    || medyaOnerileri.length() == 0)
                                && medyaGorselleri != null
                                && medyaGorselleri.length() > 0;
                final JSONArray kaydedilecekGorseller =
                        medyaGorselleriGosterilecek ? medyaGorselleri : null;

                gecmiseKaydet(
                        "🦅\n\n" + cevapGosterim,
                        medyaOnerileri,
                        mesajId,
                        kaydedilecekGorseller, arastirma
                );
                final String sohbetId = sohbeteMesajEkle(
                        "🦅\n\n" + cevapGosterim,
                        medyaOnerileri,
                        mesajId,
                        kaydedilecekGorseller, arastirma
                );

                if (gonderilecekResim == null) {
                    if (medyaOnerileri != null && medyaOnerileri.length() > 0) {
                        tmdbOneriKartlariEkle(cevapKarti, medyaOnerileri);
                    } else if (medyaGorselleri != null && medyaGorselleri.length() > 0) {
                        tmdbGorselleriEkle(cevapKarti, medyaGorselleri);
                    } else if (gorsellerBekliyor && ConversationUiPolicy.explicitImages(mesaj)) {
                        sunucuGalerisiniGetir(
                                cevapKarti, mesaj, cevapFinal,
                                sohbetId, mesajId);
                    } else if (yerGalerisi && ConversationUiPolicy.explicitImages(mesaj)) {
                        gorselDurumunuGoster(cevapKarti,
                                "Bu konu için uygun görsel bulunamadı.");
                    } else if (!bitcoinFiyati && finansVerisi == null && !medyaSorusu
                            && arastirma == null
                            && gorselAramasiUygunMu(mesaj, cevapFinal)) {
                        commonsGorselleriEkle(
                                cevapKarti, mesaj, cevapFinal, sohbetId, mesajId);
                    }
                }
                metniSesliOku(arastirmaMetni(cevapGosterim, arastirma));

                kaydirma.post(() ->
                        kaydirma.fullScroll(View.FOCUS_DOWN)
                );
            });
        });
    }

    private void hafizayaEkleDialogGoster() {
        EditText giris = new EditText(this);
        giris.setHint("Hafızaya eklenecek bilgi");
        giris.setSingleLine(false);

        new AlertDialog.Builder(this)
                .setTitle("➕ Hafızaya Ekle")
                .setView(giris)
                .setNegativeButton("İptal", null)
                .setPositiveButton("Ekle", (dialog, which) -> {
                    String bilgi = giris.getText().toString().trim();

                    if (bilgi.isEmpty()) {
                        Toast.makeText(this, "Hafıza bilgisi boş olamaz.", Toast.LENGTH_SHORT).show();
                        return;
                    }

                    executor.execute(() -> {
                        String sonuc = hafizaDegistirIstek(MEMORY_URL, bilgi);

                        runOnUiThread(() -> {
                            yerelMesajEkle(sonuc);
                            kaydirma.post(() ->
                                    kaydirma.fullScroll(View.FOCUS_DOWN)
                            );
                        });
                    });
                })
                .show();
    }

    private void hafizadanCikarDialogGoster() {
        EditText giris = new EditText(this);
        giris.setHint("Silinecek hafıza kaydını aynen yaz");
        giris.setSingleLine(false);

        new AlertDialog.Builder(this)
                .setTitle("🗑️ Hafızadan Çıkar")
                .setView(giris)
                .setNegativeButton("İptal", null)
                .setPositiveButton("Çıkar", (dialog, which) -> {
                    String bilgi = giris.getText().toString().trim();

                    if (bilgi.isEmpty()) {
                        Toast.makeText(this, "Silinecek bilgi boş olamaz.", Toast.LENGTH_SHORT).show();
                        return;
                    }

                    executor.execute(() -> {
                        String sonuc = hafizaDegistirIstek(
                                MEMORY_URL + "/sil",
                                bilgi
                        );

                        runOnUiThread(() -> {
                            yerelMesajEkle(sonuc);
                            kaydirma.post(() ->
                                    kaydirma.fullScroll(View.FOCUS_DOWN)
                            );
                        });
                    });
                })
                .show();
    }

    private String hafizaDegistirIstek(String adres, String bilgi) {
        HttpURLConnection baglanti = null;

        try {
            URL url = new URL(adres);
            baglanti = (HttpURLConnection) url.openConnection();
            baglanti.setRequestMethod("POST");
            baglanti.setConnectTimeout(10000);
            baglanti.setReadTimeout(15000);
            baglanti.setDoOutput(true);
            baglanti.setRequestProperty("Content-Type", "application/json; charset=UTF-8");

            JSONObject veri = new JSONObject();
            veri.put("memory", bilgi);

            byte[] veriBytes =
                    veri.toString().getBytes(StandardCharsets.UTF_8);

            OutputStream cikti = baglanti.getOutputStream();
            cikti.write(veriBytes);
            cikti.flush();
            cikti.close();

            int kod = baglanti.getResponseCode();

            InputStream akis =
                    kod >= 200 && kod < 300
                            ? baglanti.getInputStream()
                            : baglanti.getErrorStream();

            BufferedReader reader = new BufferedReader(
                    new InputStreamReader(akis, StandardCharsets.UTF_8)
            );

            StringBuilder sonuc = new StringBuilder();
            String satir;

            while ((satir = reader.readLine()) != null) {
                sonuc.append(satir);
            }

            reader.close();

            JSONObject json = new JSONObject(sonuc.toString());

            if (kod >= 200 && kod < 300 && json.optBoolean("ok", false)) {
                if (json.optBoolean("added", false)) {
                    return "🧠 Hafızaya eklendi.";
                }

                if (json.optBoolean("removed", false)) {
                    return "🗑️ Hafızadan çıkarıldı.";
                }

                return json.optString(
                        "message",
                        "🧠 İşlem tamamlandı."
                );
            }

            return "❌ Hafıza işlemi başarısız: " +
                    json.optString("error", "Bilinmeyen hata.");

        } catch (Exception e) {
            return "Bağlantı hatası: " + e.getMessage();
        } finally {
            if (baglanti != null) {
                baglanti.disconnect();
            }
        }
    }

    private String hafizaIstek() {
        HttpURLConnection baglanti = null;

        try {
            URL url = new URL(MEMORY_URL);

            baglanti = (HttpURLConnection) url.openConnection();
            baglanti.setRequestMethod("GET");
            baglanti.setConnectTimeout(10000);
            baglanti.setReadTimeout(15000);

            int kod = baglanti.getResponseCode();

            BufferedReader reader = new BufferedReader(
                    new InputStreamReader(
                            kod >= 200 && kod < 300
                                    ? baglanti.getInputStream()
                                    : baglanti.getErrorStream(),
                            StandardCharsets.UTF_8
                    )
            );

            StringBuilder sonuc = new StringBuilder();
            String satir;

            while ((satir = reader.readLine()) != null) {
                sonuc.append(satir);
            }

            reader.close();

            JSONObject json = new JSONObject(sonuc.toString());

            if (kod >= 200 &&
                    kod < 300 &&
                    json.optBoolean("ok", false)) {

                JSONObject memory =
                        json.optJSONObject("memory");

                if (memory == null) {
                    return "Hafıza şu anda boş.";
                }

                JSONArray kullanici =
                        memory.optJSONArray("kullanici");

                if (kullanici == null || kullanici.length() == 0) {
                    return "Kullanıcı hafızası şu anda boş.";
                }

                StringBuilder metin =
                        new StringBuilder();

                for (int i = 0; i < kullanici.length(); i++) {
                    metin.append("• ")
                         .append(kullanici.optString(i))
                         .append("\n");
                }

                return metin.toString().trim();
            }

            return "❌ Hafıza API hatası: " +
                    json.optString(
                            "error",
                            "Bilinmeyen hata."
                    );

        } catch (Exception e) {

              return "Bağlantı hatası: " +
                      e.getClass().getSimpleName();


        } finally {

            if (baglanti != null) {
                baglanti.disconnect();
            }
        }
    }

    private String dosyaBase64(Uri uri) {
        if (uri == null) {
            return null;
        }

        try {
            InputStream inputStream =
                    getContentResolver().openInputStream(uri);

            if (inputStream == null) {
                return null;
            }

            java.io.ByteArrayOutputStream buffer =
                    new java.io.ByteArrayOutputStream();

            byte[] parca = new byte[8192];
            int okunan;

            while ((okunan = inputStream.read(parca)) != -1) {
                buffer.write(parca, 0, okunan);
            }

            inputStream.close();

            return Base64.encodeToString(
                    buffer.toByteArray(),
                    Base64.NO_WRAP
            );

        } catch (Exception e) {
            return null;
        }
    }


    private double paraDegeriniOku(String metin) {
        String s = metin.trim().replace(" ", "");

        if (s.contains(",") && s.contains(".")) {
            if (s.lastIndexOf(',') > s.lastIndexOf('.')) {
                s = s.replace(".", "").replace(",", ".");
            } else {
                s = s.replace(",", "");
            }
        } else if (s.contains(",")) {
            s = s.replace(",", ".");
        } else if (s.contains(".")) {
            String[] parcalar = s.split("\\.", -1);
            if (parcalar.length == 2 && parcalar[1].length() <= 2) {
                // 12.50 -> 12.50
            } else {
                // 2.834 -> 2.834
                // Noktayı ondalık kabul ediyoruz.
            }
        }

        return Double.parseDouble(s);
    }









    private String arastirmaMetni(String metin, JSONObject bilgi) {
        if (bilgi == null) return metin;
        JSONArray kaynaklar = bilgi.optJSONArray("research_sources");
        if (kaynaklar == null || kaynaklar.length() == 0) return metin;
        int index = metin.lastIndexOf("\n\nKaynaklar (bağımsız doğrulama yapılmadı):\n");
        if (index >= 0) return metin.substring(0, index).trim();
        index = metin.lastIndexOf("\n\nKaynaklar:\n");
        if (index >= 0) return metin.substring(0, index).trim();
        index = metin.lastIndexOf("\nKaynak: https://");
        if (index >= 0 && !metin.substring(index + 1).contains("\n")) return metin.substring(0, index).trim();
        return metin;
    }

    private JSONObject arastirmaBilgisi(JSONObject json) {
        String durum = json.optString("research_status", "");
        if (durum.isEmpty()) return null;
        JSONObject bilgi = new JSONObject();
        try {
            bilgi.put("research_status", durum);
            bilgi.put("verification_status", json.optString("verification_status", ""));
            JSONArray kaynaklar = json.optJSONArray("research_sources");
            if (kaynaklar != null) bilgi.put("research_sources", kaynaklar);
            return bilgi;
        } catch (org.json.JSONException e) { return null; }
    }

    private boolean yerelYanitMi(JSONObject bilgi) {
        return bilgi != null && "local_answer".equals(bilgi.optString("research_status", ""));
    }

    private void arastirmaKartlariEkle(LinearLayout kart, JSONObject bilgi) {
        if (bilgi == null || yerelYanitMi(bilgi)) return;
        String durum = bilgi.optString("research_status", "");
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(12, 12, 12, 12);
        panel.setBackground(yuvarlakArkaPlan(Color.rgb(244, 247, 250), Color.rgb(211, 222, 232), 12));
        TextView baslik = new TextView(this);
        baslik.setText(ResearchStatusLabel.text(durum, bilgi.optString("verification_status", "")));
        baslik.setTextColor(Color.rgb(42, 58, 72));
        baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        panel.addView(baslik);
        JSONArray kaynaklar = bilgi.optJSONArray("research_sources");
        if (kaynaklar != null) for (int i = 0; i < kaynaklar.length(); i++) {
            JSONObject kaynak = kaynaklar.optJSONObject(i);
            if (kaynak == null) continue;
            String adres = kaynak.optString("url", "");
            final Uri uri;
            try {
                java.net.URI parsed = new java.net.URI(adres);
                if (!"https".equalsIgnoreCase(parsed.getScheme()) || parsed.getHost() == null
                        || parsed.getUserInfo() != null) continue;
                uri = Uri.parse(adres);
            } catch (Exception e) { continue; }
            String tur = kaynak.optString("source_type", "");
            String etiket = "official_api".equals(tur) ? "Resmî API"
                    : "reported_official_domain".equals(tur) ? "Bildirilen resmî alan adı"
                    : "user_content".equals(tur) ? "Kullanıcı içeriği" : "Kaynak";
            TextView link = new TextView(this);
            link.setText("[" + kaynak.optInt("id", i + 1) + "] "
                    + kaynak.optString("title", "Kaynağı aç") + " · " + etiket + " ↗");
            link.setTextColor(Color.rgb(34, 88, 108));
            link.setTextSize(14);
            link.setPadding(0, 12, 0, 12);
            link.setOnClickListener(v -> {
                try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                catch (Exception e) { Toast.makeText(this, "Kaynak açılamadı.", Toast.LENGTH_SHORT).show(); }
            });
            panel.addView(link);
        }
        kart.addView(panel, Math.max(0, kart.getChildCount() - 1));
    }

    private static class ApiCevap {
        String answer = "Eagle-AI cevap vermedi.";
        JSONArray mediaItems;
        JSONObject research;
        JSONArray codeFindings;
        JSONArray mediaImages;
        boolean placeGallery;
        boolean imagesPending;
        boolean mediaQuery;
        boolean bitcoinPrice;
        String bitcoinUsd = "";
        String bitcoinUpdatedAt = "";
        JSONObject financeData;
        String financialCalculation = "";
        JSONObject projectFiles;
        String projectName = "eagle_project";
    }

    private ApiCevap geminiIstek(String mesaj, Uri resimUri, long contextEpoch) {

        HttpURLConnection baglanti = null;

        try {

              android.util.Log.d("EAGLE_NET", "API bağlantısı başlıyor: " + API_URL);
            URL url = new URL(API_URL);

            baglanti =
                    (HttpURLConnection) url.openConnection();
              android.util.Log.d("EAGLE_NET", "HttpURLConnection oluşturuldu");

            baglanti.setRequestMethod("POST");
            baglanti.setConnectTimeout(10000);
            baglanti.setReadTimeout(60000);
            baglanti.setDoOutput(true);
            baglanti.setRequestProperty(
                    "Content-Type",
                    "application/json; charset=UTF-8"
            );

            JSONArray history = new JSONArray();

            for (SessionHistory.Turn turn : gecmis.snapshot(contextEpoch)) {
                history.put(new JSONObject().put("role", "user").put("text", turn.question));
                history.put(new JSONObject().put("role", "model").put("text", turn.answer));
            }

            JSONObject body = new JSONObject();

            body.put("message", mesaj);
            String preference = DeviceProfile.open(this).preference();
            if (!preference.isEmpty()) body.put("response_preference", preference);
            if (resimUri == null) {
                body.put("defer_images", true);
            }
            body.put("history", history);

            // 📎 Seçilen dosyayı API'ye gönder
            if (resimUri != null) {
                String dosya64 = dosyaBase64(resimUri);
                String mime = getContentResolver()
                        .getType(resimUri);

                if (dosya64 != null) {
                    body.put("file_base64", dosya64);
                    body.put(
                            "file_mime",
                            mime != null
                                    ? mime
                                    : "application/octet-stream"
                    );
                }
            }

            byte[] veri =
                    body.toString()
                            .getBytes(StandardCharsets.UTF_8);

            OutputStream output =
                    baglanti.getOutputStream();
              android.util.Log.d("EAGLE_NET", "OutputStream alındı");

            output.write(veri);
            output.flush();
            output.close();

            int kod = baglanti.getResponseCode();
              android.util.Log.d("EAGLE_NET", "HTTP cevap kodu alındı: " + kod);

            String contentType = baglanti.getContentType();
            InputStream yanitAkisi = (kod >= 200 && kod < 300)
                    ? baglanti.getInputStream()
                    : baglanti.getErrorStream();

            StringBuilder sonuc = new StringBuilder();

            if (yanitAkisi != null) {
                try (BufferedReader reader = new BufferedReader(
                        new InputStreamReader(
                                yanitAkisi,
                                StandardCharsets.UTF_8
                        )
                )) {
                    String satir;
                    while ((satir = reader.readLine()) != null) {
                        sonuc.append(satir);
                    }
                }
            }

            String yanitMetni = sonuc.toString().trim();

            if (yanitMetni.isEmpty()) {
                android.util.Log.e(
                        "EAGLE_NET",
                        "API boş yanıt döndürdü. HTTP=" + kod
                                + " Content-Type=" + contentType
                );

                ApiCevap hataCevap = new ApiCevap();
                hataCevap.answer = "API boş yanıt döndürdü. HTTP kodu: " + kod;
                return hataCevap;
            }

            JSONObject cevapJson;

            try {
                cevapJson = new JSONObject(yanitMetni);
            } catch (org.json.JSONException jsonHatasi) {
                String onizleme = yanitMetni.substring(
                        0, Math.min(300, yanitMetni.length())
                );

                android.util.Log.e(
                        "EAGLE_NET",
                        "API geçersiz JSON döndürdü. HTTP=" + kod
                                + " Content-Type=" + contentType
                                + " Yanıt=" + onizleme,
                        jsonHatasi
                );

                ApiCevap hataCevap = new ApiCevap();
                hataCevap.answer = "API geçersiz yanıt döndürdü. HTTP kodu: "
                        + kod + " (" + jsonHatasi.getClass().getSimpleName() + ")";
                return hataCevap;
            }

            // Lesson 56: an explicit gallery is independent of text evidence.
            // Keep the unverified research status and answer, even if the
            // text request failed, without treating arbitrary errors as success.
            JSONObject sunum = cevapJson.optJSONObject("presentation_requested");
            boolean bagimsizGaleri = ResearchStatusLabel.independentGallery(
                    cevapJson.optString("reasoning_version"),
                    sunum != null && sunum.optBoolean("images", false),
                    cevapJson.optBoolean("place_gallery", false),
                    cevapJson.optString("answer", ""));
            if (kod >= 200 &&
                    kod < 300 &&
                    (cevapJson.optBoolean("ok", false) || bagimsizGaleri)) {

                ApiCevap apiCevap = new ApiCevap();
                apiCevap.answer = cevapJson.optString(
                        "answer",
                        "Eagle-AI cevap vermedi."
                );

                apiCevap.research = arastirmaBilgisi(cevapJson);
                apiCevap.mediaItems = cevapJson.optJSONArray("media_items");
                apiCevap.codeFindings = cevapJson.optJSONArray("findings");
                apiCevap.placeGallery = cevapJson.optBoolean("place_gallery", false);
                apiCevap.imagesPending = cevapJson.optBoolean("images_pending", false);
                apiCevap.mediaQuery = cevapJson.optBoolean("media_query", false);
                apiCevap.bitcoinPrice = cevapJson.optBoolean("bitcoin_price", false);
                apiCevap.bitcoinUsd = cevapJson.optString("bitcoin_usd", "");
                apiCevap.bitcoinUpdatedAt = cevapJson.optString("bitcoin_updated_at", "");
                apiCevap.financeData = cevapJson.optJSONObject("finance_data");
                apiCevap.financialCalculation = cevapJson.optString("financial_calculation", "");
                apiCevap.projectFiles = cevapJson.optJSONObject("dosyalar");
                apiCevap.projectName = cevapJson.optString(
                        "proje_adi", "eagle_project"
                );
                JSONObject medya = cevapJson.optJSONObject("media_images");
                if (medya != null) {
                    JSONArray gorseller = new JSONArray();

                    String afis = medya.optString("poster_url", "");
                    String arkaPlan = medya.optString("backdrop_url", "");

                    if (!afis.isEmpty() && !afis.equals("null")) {
                        JSONObject item = new JSONObject();
                        item.put("url", afis);
                        item.put("type", "poster");
                        gorseller.put(item);
                    }

                    if (!arkaPlan.isEmpty() && !arkaPlan.equals("null")) {
                        JSONObject item = new JSONObject();
                        item.put("url", arkaPlan);
                        item.put("type", "backdrop");
                        gorseller.put(item);
                    }

                    JSONArray ekGorseller = medya.optJSONArray("images");
                    if (ekGorseller != null) {
                        for (int i = 0; i < ekGorseller.length(); i++) {
                            JSONObject item = ekGorseller.optJSONObject(i);
                            if (item != null && item.has("url")) {
                                gorseller.put(item);
                            }
                        }
                    }

                    JSONArray oyuncular = medya.optJSONArray("cast");
                    if (oyuncular != null) {
                        for (int i = 0; i < oyuncular.length(); i++) {
                            JSONObject kisi = oyuncular.optJSONObject(i);
                            if (kisi != null && kisi.has("image_url")) {
                                JSONObject item = new JSONObject();
                                item.put("url", kisi.optString("image_url"));
                                item.put("type", "cast");
                                item.put("name", kisi.optString("name"));
                                item.put("character", kisi.optString("character"));
                                gorseller.put(item);
                            }
                        }
                    }

                    apiCevap.mediaImages = gorseller;
                }

                String cevap = apiCevap.answer;


                return apiCevap;
            }

            ApiCevap hataCevap = new ApiCevap();
            hataCevap.research = arastirmaBilgisi(cevapJson);
            if (hataCevap.research != null && !cevapJson.optString("answer", "").trim().isEmpty()) {
                hataCevap.answer = cevapJson.optString("answer");
                return hataCevap;
            }
            String hataMetni = cevapJson.optString("error", "").trim();
            if (hataMetni.isEmpty() || "null".equals(hataMetni)) {
                hataMetni = cevapJson.optString("answer", "").trim();
            }
            hataCevap.answer = hataMetni.isEmpty() || "null".equals(hataMetni)
                    ? "API geçerli bir cevap döndürmedi." : hataMetni;
            return hataCevap;

        } catch (Exception e) {

            android.util.Log.e(
                    "EAGLE_NET",
                    "AĞ HATASI: " + e.getClass().getSimpleName() +
                    " | " + String.valueOf(e.getMessage()),
                    e
            );

            ApiCevap hataCevap = new ApiCevap();
            hataCevap.answer = "Bağlantı hatası: " +
                    e.getClass().getSimpleName();
            return hataCevap;

        } finally {

            if (baglanti != null) {
                baglanti.disconnect();
            }
        }
    }

    private void yerelMesajEkle(String mesaj) {

        mesajAlani.addView(mesajOlustur(mesaj));

        kaydirma.post(() ->
                kaydirma.fullScroll(View.FOCUS_DOWN)
        );
    }

    private static final String SOHBET_PREF = "eagle_sohbetler";
    private static final String SOHBET_KEY = "sohbetler";
    private static String aktifSohbetId = null;

    // Tüm SharedPreferences okuma-değiştirme-yazma işlemleri bu kilitle yapılır.
    // Arayüz iş parçacığı ile görsel iş parçacığı birbirinin kaydını ezemez.
    private static final Object KAYIT_KILIDI = new Object();

    private static final String GECMIS_PREF = "eagle_gecmis";
    private static final String GECMIS_KEY = "mesajlar";

    private void mesajKaydiniEkle(
            JSONArray mesajlar,
            String metin,
            JSONArray medyaOnerileri
    ) {
        mesajKaydiniEkle(mesajlar, metin, medyaOnerileri, null, null);
    }

    // mesajId verilirse kayıt her zaman JSONObject olur ve "mesaj_id" taşır;
    // Wikimedia galerisi daha sonra bu kimlik üzerinden bağlanır.
    private void mesajKaydiniEkle(
            JSONArray mesajlar,
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri
    ) {
        mesajKaydiniEkle(mesajlar, metin, medyaOnerileri, mesajId, medyaGorselleri, null);
    }

    private void mesajKaydiniEkle(
            JSONArray mesajlar,
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri,
            JSONObject arastirma
    ) {
        boolean medyaVar = medyaOnerileri != null && medyaOnerileri.length() > 0;
        boolean gorselVar = medyaGorselleri != null && medyaGorselleri.length() > 0;
        boolean idVar = mesajId != null && !mesajId.isEmpty();

        if (!medyaVar && !gorselVar && !idVar) {
            mesajlar.put(metin);
            return;
        }

        try {
            JSONObject kayit = new JSONObject();
            kayit.put("metin", metin);
            if (idVar) {
                kayit.put("mesaj_id", mesajId);
            }
            if (medyaVar) {
                kayit.put("media_items", new JSONArray(medyaOnerileri.toString()));
            }
            if (gorselVar) {
                kayit.put("media_images", new JSONArray(medyaGorselleri.toString()));
            }
            if (arastirma != null) kayit.put("research", arastirma);
            mesajlar.put(kayit);
        } catch (Exception e) {
            android.util.Log.e("EagleGorsel", "Mesaj kaydı oluşturulamadı.", e);
            mesajlar.put(metin);
        }
    }


    // Wikimedia görsellerini, kimliği (mesaj_id) verilen EagleAI yanıtına bağla.
    // "Son 🦅 mesajı" tahmini yoktur; kimlik eşleşmezse hiçbir kayda dokunulmaz.
    private boolean galeriAlaniniMesajKaydinaEkle(
            JSONArray mesajlar,
            String mesajId,
            JSONArray galeriItems
    ) {
        if (mesajlar == null || mesajId == null || mesajId.isEmpty()
                || galeriItems == null || galeriItems.length() == 0) {
            return false;
        }

        try {
            for (int i = mesajlar.length() - 1; i >= 0; i--) {
                JSONObject kayit = mesajlar.optJSONObject(i);
                if (kayit == null) continue;

                if (!mesajId.equals(kayit.optString("mesaj_id", ""))) {
                    continue;
                }

                kayit.put(
                        "gallery_items",
                        new JSONArray(galeriItems.toString())
                );
                mesajlar.put(i, kayit);
                return true;
            }
        } catch (Exception e) {
            android.util.Log.e(
                    "EagleGorsel",
                    "Galeri mesaj kaydına eklenemedi.",
                    e
            );
        }

        return false;
    }

    // Arka plan iş parçacığından çağrılır; commit() ile yazıldığı için
    // kayıt dönüşte diske işlenmiş olur.
    private boolean mesajaGaleriKaydet(
            String sohbetId,
            String mesajId,
            JSONArray galeriItems
    ) {
        if (mesajId == null || mesajId.isEmpty()
                || galeriItems == null || galeriItems.length() == 0) {
            android.util.Log.w(
                    "EagleGorsel",
                    "Galeri kaydedilemedi: mesaj kimliği veya galeri boş."
            );
            return false;
        }

        boolean sohbetKaydedildi = false;
        boolean gecmisKaydedildi = false;

        synchronized (KAYIT_KILIDI) {
            // Genel sohbet geçmişi.
            try {
                SharedPreferences gecmisSp =
                        getSharedPreferences(GECMIS_PREF, MODE_PRIVATE);

                JSONArray gecmisDizi = new JSONArray(
                        gecmisSp.getString(GECMIS_KEY, "[]")
                );

                if (galeriAlaniniMesajKaydinaEkle(
                        gecmisDizi, mesajId, galeriItems)) {
                    gecmisKaydedildi = gecmisSp.edit()
                            .putString(GECMIS_KEY, gecmisDizi.toString())
                            .commit();
                }
            } catch (Exception e) {
                android.util.Log.e(
                        "EagleGorsel",
                        "Genel geçmiş galeri kaydı güncellenemedi.",
                        e
                );
            }

            // Mesajın ait olduğu sohbet (aktif sohbet değil, gönderilirken
            // yakalanan sohbet kimliği).
            try {
                if (sohbetId != null && !sohbetId.isEmpty()) {
                    SharedPreferences sohbetSp =
                            getSharedPreferences(SOHBET_PREF, MODE_PRIVATE);

                    JSONArray sohbetler = new JSONArray(
                            sohbetSp.getString(SOHBET_KEY, "[]")
                    );

                    for (int i = 0; i < sohbetler.length(); i++) {
                        JSONObject sohbet = sohbetler.optJSONObject(i);
                        if (sohbet == null) continue;

                        if (!sohbetId.equals(sohbet.optString("id", ""))) {
                            continue;
                        }

                        JSONArray mesajlar = sohbet.optJSONArray("mesajlar");

                        if (galeriAlaniniMesajKaydinaEkle(
                                mesajlar, mesajId, galeriItems)) {
                            sohbet.put("mesajlar", mesajlar);
                            sohbetKaydedildi = sohbetSp.edit()
                                    .putString(
                                            SOHBET_KEY,
                                            sohbetler.toString()
                                    )
                                    .commit();
                        }

                        break;
                    }
                }
            } catch (Exception e) {
                android.util.Log.e(
                        "EagleGorsel",
                        "Sohbet galeri kaydı güncellenemedi.",
                        e
                );
            }
        }

        android.util.Log.i(
                "EagleGorsel",
                "Galeri kaydı: sohbet=" + sohbetKaydedildi
                        + ", geçmiş=" + gecmisKaydedildi
                        + ", mesaj_id=" + mesajId
        );

        return sohbetKaydedildi || gecmisKaydedildi;
    }

    // Kayıtlı Wikimedia görsellerini sohbet geçmişinde yeniden göster.
    private void kayitliWikimediaGalerisiniGoster(
            LinearLayout kart,
            JSONArray items
    ) {
        if (kart == null || items == null || items.length() == 0) {
            return;
        }

        LinearLayout galeri = new LinearLayout(this);
        galeri.setOrientation(LinearLayout.VERTICAL);
        galeri.setPadding(0, 10, 0, 10);

        for (int i = 0; i < items.length(); i++) {
            JSONObject item = items.optJSONObject(i);
            if (item == null) continue;

            String baslik = item.optString(
                    "title", "Wikimedia Commons"
            ).replaceFirst("(?i)^File:", "").replace('_', ' ');

            String thumb = item.optString("thumb", "");
            String original = item.optString("original", "");
            String kaynak = item.optString("source", original);

            if (thumb.isEmpty()) thumb = original;
            if (original.isEmpty()) original = thumb;
            if (kaynak.isEmpty()) kaynak = original;
            if (thumb.isEmpty()) continue;

            TextView baslikView = new TextView(this);
            baslikView.setText("🖼 " + baslik);
            baslikView.setTextSize(12);
            baslikView.setTextColor(Color.GRAY);
            galeri.addView(baslikView);

            ImageView resim = new ImageView(this);
            resim.setAdjustViewBounds(true);
            resim.setScaleType(ImageView.ScaleType.FIT_CENTER);
            resim.setContentDescription(baslik);
            resim.setMaxHeight(420);
            resim.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));

            final String kaynakAdresi = kaynak;

            resim.setOnClickListener(v -> {
                try {
                    startActivity(new Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse(kaynakAdresi)
                    ));
                } catch (Exception ignored) {}
            });

            galeri.addView(resim);

            TextView kaynakView = new TextView(this);
            String kategori = item.optString("category", "");
            kaynakView.setText("Kaynak: " +
                    ("NASA".equalsIgnoreCase(kategori)
                            ? "NASA Image and Video Library"
                            : ("Bing".equalsIgnoreCase(kategori)
                            ? "Bing" : "Wikimedia Commons")));
            kaynakView.setTextSize(11);
            kaynakView.setTextColor(Color.GRAY);
            kaynakView.setOnClickListener(v -> {
                try {
                    startActivity(new Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse(kaynakAdresi)
                    ));
                } catch (Exception ignored) {}
            });

            galeri.addView(kaynakView);

            final String kucukAdres = thumb;
            final String orijinalAdres = original;

            gorselExecutor.execute(() -> {
                try {
                    Bitmap bitmap = wikimediaGorselIndir(
                            kucukAdres, orijinalAdres
                    );

                    if (bitmap != null && !isFinishing()) {
                        runOnUiThread(() -> {
                            if (resim.getParent() != null) {
                                resim.setImageBitmap(bitmap);
                            }
                        });
                    } else {
                        runOnUiThread(() -> {
                            if (resim.getParent() != null) {
                                resim.setImageResource(
                                        android.R.drawable.ic_menu_report_image
                                );
                            }
                        });
                    }
                } catch (Exception e) {
                    android.util.Log.e(
                            "EagleGorsel",
                            "Kayıtlı görsel yüklenemedi.",
                            e
                    );
                }
            });
        }

        if (galeri.getChildCount() > 0) {
            int index = Math.max(0, kart.getChildCount() - 1);
            kart.addView(galeri, index);
        }
    }

    private void kayitliMesajiGoster(JSONArray mesajlar, int index) {
        Object kayit = mesajlar.opt(index);
        String metin;
        JSONArray medyaOnerileri = null;
        JSONArray medyaGorselleri = null;
        JSONArray galeriItems = null;
        JSONObject arastirma = null;

        if (kayit instanceof JSONObject) {
            JSONObject mesaj = (JSONObject) kayit;
            metin = mesaj.optString("metin", "");
            medyaOnerileri = mesaj.optJSONArray("media_items");
            medyaGorselleri = mesaj.optJSONArray("media_images");
            galeriItems = mesaj.optJSONArray("gallery_items");
            arastirma = mesaj.optJSONObject("research");
        } else {
            metin = mesajlar.optString(index, "");
        }

        LinearLayout kart = mesajOlustur(arastirmaMetni(metin, arastirma), null, arastirma != null);
        arastirmaKartlariEkle(kart, arastirma);
        mesajAlani.addView(kart);

        if (medyaOnerileri != null && medyaOnerileri.length() > 0) {
            tmdbOneriKartlariEkle(kart, medyaOnerileri);
        } else if (medyaGorselleri != null && medyaGorselleri.length() > 0) {
            tmdbGorselleriEkle(kart, medyaGorselleri);
        }

        if (galeriItems != null && galeriItems.length() > 0) {
            kayitliWikimediaGalerisiniGoster(kart, galeriItems);
        }
    }

    private void gecmiseKaydet(String metin) {
        gecmiseKaydet(metin, null);
    }

    private void gecmiseKaydet(String metin, JSONArray medyaOnerileri) {
        gecmiseKaydet(metin, medyaOnerileri, null, null);
    }

    private void gecmiseKaydet(
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri
    ) {
        gecmiseKaydet(metin, medyaOnerileri, mesajId, medyaGorselleri, null);
    }

    private void gecmiseKaydet(
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri,
            JSONObject arastirma
    ) {
        synchronized (KAYIT_KILIDI) {
            try {
                SharedPreferences sp = getSharedPreferences(GECMIS_PREF, MODE_PRIVATE);
                String mevcut = sp.getString(GECMIS_KEY, "[]");
                JSONArray dizi = new JSONArray(mevcut);
                mesajKaydiniEkle(
                        dizi, metin, medyaOnerileri, mesajId, medyaGorselleri, arastirma
                );
                sp.edit().putString(GECMIS_KEY, dizi.toString()).apply();
            } catch (Exception e) {
                android.util.Log.e("EagleGorsel", "Geçmişe kaydedilemedi.", e);
            }
        }
    }

    private void gecmisiYukle() {
        try {
            SharedPreferences sp = getSharedPreferences(GECMIS_PREF, MODE_PRIVATE);
            String mevcut = sp.getString(GECMIS_KEY, "[]");
            JSONArray dizi = new JSONArray(mevcut);

            for (int i = 0; i < dizi.length(); i++) {
                kayitliMesajiGoster(dizi, i);
            }
        } catch (Exception e) {
            // Yüklenemezse sessizce geç.
        }
    }

    private void gecmisiTemizle() {
        gecmis.clear();
        synchronized (KAYIT_KILIDI) {
            SharedPreferences sp = getSharedPreferences(GECMIS_PREF, MODE_PRIVATE);
            sp.edit().putString(GECMIS_KEY, "[]").apply();
        }
        mesajAlani.removeAllViews();
        mesajAlani.addView(mesajOlustur(
                "🦅 " + DeviceProfile.open(this).greeting()
        ));
    }


      private void sonSohbetleriGoster() {
          try {
              SharedPreferences sp = getSharedPreferences(SOHBET_PREF, MODE_PRIVATE);
              String mevcut = sp.getString(SOHBET_KEY, "[]");
              JSONArray sohbetler = new JSONArray(mevcut);

              LinearLayout liste = new LinearLayout(this);
              liste.setOrientation(LinearLayout.VERTICAL);
              int padding = 24;
              liste.setPadding(padding, padding, padding, padding);

              if (sohbetler.length() == 0) {
                  TextView bos = new TextView(this);
                  bos.setText("🕘 Henüz kayıtlı sohbet yok.");
                  bos.setTextSize(17);
                  bos.setPadding(12, 20, 12, 20);
                  liste.addView(bos);
              } else {
                  for (int i = 0; i < sohbetler.length(); i++) {
                      JSONObject sohbet = sohbetler.getJSONObject(i);

                      String id = sohbet.optString("id", "");
                      String baslik = sohbet.optString("baslik", "Yeni Sohbet");
                      String tarih = sohbet.optString("tarih", "");

                      TextView satir = new TextView(this);
                      satir.setText("💬 " + baslik + "\n🕒 " + tarih);
                      satir.setTextSize(16);
                      satir.setPadding(16, 20, 16, 20);

                      satir.setOnClickListener(v -> sohbetYukle(id));

                      satir.setOnLongClickListener(v -> {
                          sohbetSilOnayi(id, baslik);
                          return true;
                      });

                      liste.addView(satir);

                      View ayirici = new View(this);
                      ayirici.setLayoutParams(new LinearLayout.LayoutParams(
                              LinearLayout.LayoutParams.MATCH_PARENT, 1
                      ));
                      liste.addView(ayirici);
                  }
              }

              AlertDialog dialog = new AlertDialog.Builder(this)
                      .setTitle("🕘 Son Sohbetler")
                      .setView(liste)
                      .setPositiveButton("Kapat", null)
                      .create();

              dialog.show();

          } catch (Exception e) {
              Toast.makeText(
                      this,
                      "Sohbetler yüklenemedi.",
                      Toast.LENGTH_SHORT
              ).show();
          }
      }

              private void yeniSohbet() {
            gecmis.clear();
            aktifSohbetId = null;
            mesajAlani.removeAllViews();

            mesajAlani.addView(
                    mesajOlustur(
                            "🦅 " + DeviceProfile.open(this).greeting()
                    )
            );
        }

private void sohbetYukle(String id) {
        try {
            SharedPreferences sp = getSharedPreferences(SOHBET_PREF, MODE_PRIVATE);
            String mevcut = sp.getString(SOHBET_KEY, "[]");
            JSONArray sohbetler = new JSONArray(mevcut);

            for (int i = 0; i < sohbetler.length(); i++) {
                JSONObject sohbet = sohbetler.getJSONObject(i);

                if (id.equals(sohbet.optString("id", ""))) {
                    gecmis.clear();
                    aktifSohbetId = id;

                    mesajAlani.removeAllViews();

                    JSONArray mesajlar = sohbet.optJSONArray("mesajlar");
                    ArrayList<SessionHistory.ArchiveRow> rows = new ArrayList<>();
                    if (mesajlar != null) {
                        for (int j = Math.max(0, mesajlar.length() - 20); j < mesajlar.length(); j++) {
                            Object item = mesajlar.opt(j);
                            if (item instanceof JSONObject) {
                                JSONObject obj = (JSONObject) item;
                                rows.add(SessionHistory.archiveRow(obj.optString("metin", ""), obj.optBoolean("context_blocked", false)));
                            } else rows.add(SessionHistory.archiveRow(item instanceof String ? (String) item : "", false));
                        }
                    }
                    gecmis.restoreArchive(rows);

                    if (mesajlar != null) {
                        for (int j = 0; j < mesajlar.length(); j++) {
                            kayitliMesajiGoster(mesajlar, j);
                        }
                    }

                    kaydirma.post(() ->
                            kaydirma.fullScroll(View.FOCUS_DOWN)
                    );

                    Toast.makeText(
                            this,
                            "💬 Sohbet açıldı",
                            Toast.LENGTH_SHORT
                    ).show();

                    break;
                }
            }

        } catch (Exception e) {
            Toast.makeText(
                    this,
                    "Sohbet açılamadı.",
                    Toast.LENGTH_SHORT
            ).show();
        }
    }

    private void sohbetSilOnayi(String id, String baslik) {
          new AlertDialog.Builder(this)
                  .setTitle("🗑️ Sohbeti Sil")
                  .setMessage(
                          "Bu sohbet silinsin mi?\n\n" +
                          baslik
                  )
                  .setNegativeButton("Vazgeç", null)
                  .setPositiveButton("Sil", (dialog, which) -> sohbetSil(id))
                  .show();
      }

      private void sohbetSil(String id) {
          synchronized (KAYIT_KILIDI) {
              sohbetSilKilitsiz(id);
          }
      }

      private void sohbetSilKilitsiz(String id) {
          try {
              SharedPreferences sp = getSharedPreferences(SOHBET_PREF, MODE_PRIVATE);
              String mevcut = sp.getString(SOHBET_KEY, "[]");
              JSONArray eski = new JSONArray(mevcut);
              JSONArray yeni = new JSONArray();

              for (int i = 0; i < eski.length(); i++) {
                  JSONObject sohbet = eski.getJSONObject(i);

                  if (!id.equals(sohbet.optString("id", ""))) {
                      yeni.put(sohbet);
                  }
              }

              sp.edit()
                      .putString(SOHBET_KEY, yeni.toString())
                      .apply();

              if (id.equals(aktifSohbetId)) {
                  gecmis.clear();
                  aktifSohbetId = null;
              }

              Toast.makeText(
                      this,
                      "🗑️ Sohbet silindi",
                      Toast.LENGTH_SHORT
              ).show();

          } catch (Exception e) {
              Toast.makeText(
                      this,
                      "Sohbet silinemedi.",
                      Toast.LENGTH_SHORT
              ).show();
          }
      }

    private void sohbeteMesajEkle(String metin) {
        sohbeteMesajEkle(metin, null, null, null);
    }

    private void sohbeteMesajEkle(String metin, JSONArray medyaOnerileri) {
        sohbeteMesajEkle(metin, medyaOnerileri, null, null);
    }

    // Mesajın yazıldığı sohbetin kimliğini döndürür (hata olursa null).
    private String sohbeteMesajEkle(
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri
    ) {
        return sohbeteMesajEkle(metin, medyaOnerileri, mesajId, medyaGorselleri, null);
    }

    private String sohbeteMesajEkle(
            String metin,
            JSONArray medyaOnerileri,
            String mesajId,
            JSONArray medyaGorselleri,
            JSONObject arastirma
    ) {
        return sohbeteMesajEkle(metin, medyaOnerileri, mesajId, medyaGorselleri, arastirma, false);
    }

    private String sohbeteMesajEkle(
            String metin, JSONArray medyaOnerileri, String mesajId,
            JSONArray medyaGorselleri, JSONObject arastirma, boolean contextBlocked
    ) {
        synchronized (KAYIT_KILIDI) {
            try {
                SharedPreferences sp = getSharedPreferences(SOHBET_PREF, MODE_PRIVATE);
                String mevcut = sp.getString(SOHBET_KEY, "[]");
                JSONArray sohbetler = new JSONArray(mevcut);

                if (aktifSohbetId == null) {
                    String id = String.valueOf(System.currentTimeMillis());

                    String baslik = metin;
                    if (baslik.startsWith("Sen: ")) {
                        baslik = baslik.substring(5).trim();
                    }
                    if (baslik.length() > 45) {
                        baslik = baslik.substring(0, 45) + "...";
                    }

                    JSONObject sohbet = new JSONObject();
                    sohbet.put("id", id);
                    sohbet.put("baslik", baslik);
                    sohbet.put(
                            "tarih",
                            new SimpleDateFormat(
                                    "dd.MM.yyyy HH:mm",
                                    java.util.Locale.getDefault()
                            ).format(new Date())
                    );

                    JSONArray mesajlar = new JSONArray();
                    if (contextBlocked) mesajlar.put(new JSONObject().put("metin", metin).put("context_blocked", true));
                    else mesajKaydiniEkle(
                            mesajlar, metin, medyaOnerileri, mesajId, medyaGorselleri, arastirma
                    );
                    sohbet.put("mesajlar", mesajlar);

                    JSONArray yeniSohbetler = new JSONArray();
                    yeniSohbetler.put(sohbet);

                    for (int i = 0; i < sohbetler.length(); i++) {
                        yeniSohbetler.put(sohbetler.getJSONObject(i));
                    }

                    sp.edit()
                            .putString(SOHBET_KEY, yeniSohbetler.toString())
                            .apply();

                    aktifSohbetId = id;
                } else {
                    for (int i = 0; i < sohbetler.length(); i++) {
                        JSONObject sohbet = sohbetler.getJSONObject(i);

                        if (aktifSohbetId.equals(sohbet.optString("id", ""))) {
                            JSONArray mesajlar = sohbet.optJSONArray("mesajlar");

                            if (mesajlar == null) {
                                mesajlar = new JSONArray();
                                sohbet.put("mesajlar", mesajlar);
                            }

                            if (contextBlocked) mesajlar.put(new JSONObject().put("metin", metin).put("context_blocked", true));
                            else mesajKaydiniEkle(
                                    mesajlar, metin, medyaOnerileri,
                                    mesajId, medyaGorselleri, arastirma
                            );
                            sohbet.put(
                                    "tarih",
                                    new SimpleDateFormat(
                                            "dd.MM.yyyy HH:mm",
                                            java.util.Locale.getDefault()
                                    ).format(new Date())
                            );
                            break;
                        }
                    }

                    sp.edit()
                            .putString(SOHBET_KEY, sohbetler.toString())
                            .apply();
                }

                return aktifSohbetId;
            } catch (Exception e) {
                android.util.Log.e("EagleGorsel", "Sohbet kaydedilemedi.", e);
                Toast.makeText(
                        this,
                        "Sohbet kaydedilemedi.",
                        Toast.LENGTH_SHORT
                ).show();
                return null;
            }
        }
    }

    private CharSequence renklendirKod(String kod) {
        return renklendirKod(kod, null);
    }

    private CharSequence renklendirKod(String kod, JSONArray bulgular) {
        SpannableStringBuilder styled = new SpannableStringBuilder(kod);
        Pattern tokenPattern = Pattern.compile(
                "#[^\\n]*|\"(?:\\\\.|[^\"])*\"|'(?:\\\\.|[^'\\\\])*'|\\b\\d+(?:\\.\\d+)?\\b|\\b(def|return|if|else|elif|for|while|import|from|class|try|except|with|as|True|False|None)\\b"
        );
        Matcher tokenMatcher = tokenPattern.matcher(kod);
        while (tokenMatcher.find()) {
            String token = tokenMatcher.group();
            int color;
            if (token.startsWith("#")) {
                color = Color.rgb(69, 119, 83);
            } else if (token.startsWith("\"") || token.startsWith("'")) {
                color = Color.rgb(164, 91, 35);
            } else if (Character.isDigit(token.charAt(0))) {
                color = Color.rgb(22, 119, 128);
            } else {
                color = Color.rgb(75, 91, 155);
            }
            styled.setSpan(new ForegroundColorSpan(color),
                    tokenMatcher.start(), tokenMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }

        if (bulgular == null || bulgular.length() == 0) return styled;

        int bas = 0;
        int satirNo = 1;
        while (bas < kod.length()) {
            int bit = kod.indexOf('\n', bas);
            if (bit < 0) bit = kod.length();

            for (int i = 0; i < bulgular.length(); i++) {
                JSONObject b = bulgular.optJSONObject(i);
                if (b == null || b.optInt("satir", -1) != satirNo || bit <= bas) {
                    continue;
                }

                String tur = b.optString("tur", "").toLowerCase(java.util.Locale.ROOT);
                String seviye = b.optString("seviye", "").toLowerCase(java.util.Locale.ROOT);
                boolean hata = seviye.contains("kesin")
                        || seviye.contains("error")
                        || seviye.contains("hata")
                        || seviye.contains("kritik")
                        || seviye.contains("fatal")
                        || tur.contains("syntax")
                        || tur.contains("missingcolon")
                        || tur.contains("unclosed")
                        || tur.contains("reservedkeyword");

                boolean risk = seviye.contains("risk");

                boolean oneri = seviye.contains("öneri")
                        || seviye.contains("oneri")
                        || seviye.contains("suggestion");

                int renk;
                if (hata) {
                    renk = Color.argb(75, 220, 45, 45);
                } else if (risk) {
                    renk = Color.argb(75, 245, 190, 35);
                } else if (oneri) {
                    renk = Color.argb(75, 45, 125, 235);
                } else {
                    renk = Color.argb(65, 245, 190, 35);
                }

                styled.setSpan(new android.text.style.BackgroundColorSpan(renk),
                        bas, bit, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }

            bas = bit + 1;
            satirNo++;
        }
        return styled;
    }

    private boolean sporCevabiMi(String metin) {
        String k = metin.toLowerCase(java.util.Locale.ROOT);

        boolean sporKelimesi =
                k.contains("futbol") ||
                k.contains("voleybol") ||
                k.contains("basketbol") ||
                k.contains("tenis") ||
                k.contains("maç") ||
                k.contains("mac") ||
                k.contains("lig") ||
                k.contains("şampiyona") ||
                k.contains("sampiyona") ||
                k.contains("turnuva") ||
                k.contains("yarı final") ||
                k.contains("yari final") ||
                k.contains("çeyrek final") ||
                k.contains("ceyrek final") ||
                k.contains("final") ||
                k.contains("set") ||
                k.contains("skor") ||
                k.contains("galibiyet") ||
                k.contains("kazandı") ||
                k.contains("kazandi") ||
                k.contains("yendi") ||
                k.contains("berabere");

        boolean skorVar =
                java.util.regex.Pattern.compile(
                        "\\b\\d{1,3}\\s*[-–]\\s*\\d{1,3}\\b"
                ).matcher(k).find();

        boolean eslesmeVar =
                java.util.regex.Pattern.compile(
                        "(?m)^\\s*(?:\\*\\s*)?\\*\\*[^*\\n]+?\\s+[-–]\\s+[^*\\n]+?\\*\\*"
                ).matcher(metin).find();

        return sporKelimesi || skorVar || eslesmeVar;
    }

    private CharSequence sporMetniRenklendir(String metin) {
        SpannableStringBuilder styled = new SpannableStringBuilder(metin);

        // Maç / set skorları: 3-1, 2–1, 25-22 vb.
        Pattern skorPattern = Pattern.compile(
                "\\b\\d{1,3}\\s*[-–]\\s*\\d{1,3}\\b"
        );
        Matcher skorMatcher = skorPattern.matcher(metin);

        while (skorMatcher.find()) {
            styled.setSpan(
                    new ForegroundColorSpan(Color.rgb(255, 125, 135)),
                    skorMatcher.start(),
                    skorMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
            styled.setSpan(
                    new StyleSpan(Typeface.BOLD),
                    skorMatcher.start(),
                    skorMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
        }

        // Tarih ve saat ifadeleri
        Pattern tarihPattern = Pattern.compile(
                "\\b(?:[0-3]?\\d[./-][0-1]?\\d(?:[./-]\\d{2,4})?|[0-3]?\\d\\s+(?:Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık|Ocak|Subat|Mart|Nisan|Mayis|Haziran|Temmuz|Agustos|Eylul|Ekim|Kasim|Aralik)|(?:bugün|bugun|yarın|yarin|dün|dun)|\\b\\d{1,2}:\\d{2}\\b)"
        );
        Matcher tarihMatcher = tarihPattern.matcher(metin);

        while (tarihMatcher.find()) {
            styled.setSpan(
                    new ForegroundColorSpan(Color.rgb(90, 205, 235)),
                    tarihMatcher.start(),
                    tarihMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
            styled.setSpan(
                    new StyleSpan(Typeface.BOLD),
                    tarihMatcher.start(),
                    tarihMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
        }

        // Spor sonucunu anlatan güçlü ifadeler
        Pattern sonucPattern = Pattern.compile(
                "(?i)\\b(?:kazandı|kazandi|yendi|galip|galibiyet|maç sonucu|mac sonucu|sonuç|sonuc|skor|yarı final|yari final|çeyrek final|ceyrek final|final)\\b"
        );
        Matcher sonucMatcher = sonucPattern.matcher(metin);

        while (sonucMatcher.find()) {
            styled.setSpan(
                    new ForegroundColorSpan(Color.rgb(105, 220, 165)),
                    sonucMatcher.start(),
                    sonucMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
            styled.setSpan(
                    new StyleSpan(Typeface.BOLD),
                    sonucMatcher.start(),
                    sonucMatcher.end(),
                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
            );
        }

        // Spor müsabakaları: takım veya oyuncu eşleşmelerini "Taraf A - Taraf B" biçiminde ayır
        Pattern sporPattern = Pattern.compile(
                "(?m)^(?:\\s*[\\*•-]\\s*)?\\*\\*([^*\\n]+?)\\s+[-–]\\s+([^*\\n]+?)\\*\\*(?=\\s*(?:\\(|-|$))"
        );
        Matcher sporMatcher = sporPattern.matcher(metin);

        while (sporMatcher.find()) {
            String spor1 = sporMatcher.group(1).trim();
            String spor2 = sporMatcher.group(2).trim();

            // Çok kısa/genel ifadeleri takım adı olarak boyama
            if (spor1.length() >= 3 && spor2.length() >= 3) {
                int spor1Baslangic = sporMatcher.start(1);
                int spor1Bitis = sporMatcher.end(1);
                int spor2Baslangic = sporMatcher.start(2);
                int spor2Bitis = sporMatcher.end(2);

                styled.setSpan(
                        new ForegroundColorSpan(Color.rgb(105, 205, 235)),
                        spor1Baslangic,
                        spor1Bitis,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                );
                styled.setSpan(
                        new StyleSpan(Typeface.BOLD),
                        spor1Baslangic,
                        spor1Bitis,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                );

                styled.setSpan(
                        new ForegroundColorSpan(Color.rgb(255, 145, 150)),
                        spor2Baslangic,
                        spor2Bitis,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                );
                styled.setSpan(
                        new StyleSpan(Typeface.BOLD),
                        spor2Baslangic,
                        spor2Bitis,
                        Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                );
            }
        }

        return styled;
    }

    private TextView normalMetinOlustur(String metin) {
        TextView tv = new TextView(this);
        String temizMetin = metin.trim();

        if (sporCevabiMi(temizMetin)) {
            tv.setText(sporMetniRenklendir(temizMetin));
        } else {
            SpannableStringBuilder bicimli = new SpannableStringBuilder(temizMetin);
            String[] satirlar = temizMetin.split("\\n", -1);
            int konum = 0;
            for (int i = 0; i < satirlar.length; i++) {
                String satir = satirlar[i].trim();
                int bas = konum;
                int son = konum + satirlar[i].length();

                if (i == 0 && !satir.isEmpty()
                        && (satir.endsWith(":") || satir.length() < 72)) {
                    bicimli.setSpan(new StyleSpan(Typeface.BOLD), bas, son,
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                    bicimli.setSpan(new ForegroundColorSpan(Color.rgb(35, 76, 105)),
                            bas, son, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                Matcher bolum = Pattern.compile(
                        "(?i)(Kompresör|Kondenser|Evaporatör|Genleşme vanası)\\s*:"
                ).matcher(satirlar[i]);
                while (bolum.find()) {
                    bicimli.setSpan(new StyleSpan(Typeface.BOLD),
                            bas + bolum.start(), bas + bolum.end(),
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                    bicimli.setSpan(new ForegroundColorSpan(Color.rgb(35, 76, 105)),
                            bas + bolum.start(), bas + bolum.end(),
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                Matcher madde = Pattern.compile("^\\s*(\\d+[.)]|[-•])\\s+").matcher(satirlar[i]);
                if (madde.find()) {
                    bicimli.setSpan(new StyleSpan(Typeface.BOLD),
                            bas + madde.start(1), bas + madde.end(1),
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
                konum = son + (i < satirlar.length - 1 ? 1 : 0);
            }
            tv.setText(bicimli, TextView.BufferType.SPANNABLE);
        }

        tv.setTextSize(16);
        tv.setTextColor(Color.rgb(35, 48, 64));
        tv.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL));
        tv.setLineSpacing(4f, 1.08f);
        tv.setTextIsSelectable(true);
        return tv;
    }

    private void uzunMetinOlustur(LinearLayout kutu, String metin) {
        String temiz = metin.trim();

        if (temiz.length() <= 1200) {
            kutu.addView(normalMetinOlustur(temiz));
            return;
        }

        final int limit = 500;
        int kes = temiz.lastIndexOf(" ", limit);

        if (kes < 300) {
            kes = limit;
        }

        final String kisaMetin = temiz.substring(0, kes).trim();
        final String tamMetin = temiz;

        LinearLayout alan = new LinearLayout(this);
        alan.setOrientation(LinearLayout.VERTICAL);

        TextView metinTv = normalMetinOlustur(kisaMetin);

        TextView devamBtn = new TextView(this);
        devamBtn.setText("Daha fazlasını göster");
        devamBtn.setTextSize(14);
        devamBtn.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        devamBtn.setTextColor(Color.rgb(39, 103, 120));
        devamBtn.setGravity(Gravity.CENTER);
        devamBtn.setPadding(18, 12, 18, 12);

        GradientDrawable kenarlik = new GradientDrawable();
        kenarlik.setColor(Color.TRANSPARENT);
        kenarlik.setStroke(2, Color.rgb(177, 205, 211));
        kenarlik.setCornerRadius(24);
        devamBtn.setBackground(kenarlik);

        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        btnLp.gravity = Gravity.CENTER_HORIZONTAL;
        btnLp.setMargins(0, 12, 0, 4);
        devamBtn.setLayoutParams(btnLp);

        devamBtn.setOnClickListener(v -> {
            boolean acik = "Daha azını göster".contentEquals(devamBtn.getText());

            if (!acik) {
                metinTv.setText(tamMetin);
                devamBtn.setText("Daha azını göster");
            } else {
                metinTv.setText(kisaMetin);
                devamBtn.setText("Daha fazlasını göster");
            }
        });

        alan.addView(metinTv);
        alan.addView(devamBtn);
        kutu.addView(alan);
    }

    private LinearLayout kodKutusuOlustur(String kod) {
        return kodKutusuOlustur(kod, null);
    }

    private LinearLayout kodKutusuOlustur(String kod, JSONArray bulgular) {
        final String kodTrim = kod.trim();

        LinearLayout disKutu = new LinearLayout(this);
        disKutu.setOrientation(LinearLayout.VERTICAL);
        disKutu.setBackgroundResource(R.drawable.kod_cercevesi);

        LinearLayout.LayoutParams disLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        disLp.setMargins(0, 12, 0, 12);
        disKutu.setLayoutParams(disLp);

        LinearLayout baslikSatiri = new LinearLayout(this);
        baslikSatiri.setOrientation(LinearLayout.HORIZONTAL);
        baslikSatiri.setGravity(Gravity.CENTER_VERTICAL);

        TextView dilEtiketi = new TextView(this);
        dilEtiketi.setText("Kod");
        dilEtiketi.setTextColor(Color.rgb(75, 99, 115));
        dilEtiketi.setTextSize(13);
        LinearLayout.LayoutParams dilLp = new LinearLayout.LayoutParams(
                0,
                LinearLayout.LayoutParams.WRAP_CONTENT,
                1f
        );
        dilEtiketi.setLayoutParams(dilLp);

        TextView kopyalaBtn = new TextView(this);
        kopyalaBtn.setText("📋");
        kopyalaBtn.setTextSize(18);
        kopyalaBtn.setPadding(16, 8, 16, 8);
        kopyalaBtn.setOnClickListener(v -> {
            ClipboardManager clipboard =
                    (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            ClipData clip = ClipData.newPlainText("Eagle Kod", kodTrim);
            clipboard.setPrimaryClip(clip);
            Toast.makeText(this, "📋 Kod kopyalandı", Toast.LENGTH_SHORT).show();
        });

        TextView buyutBtn = new TextView(this);
        buyutBtn.setText("⤢");
        buyutBtn.setTextSize(18);
        buyutBtn.setPadding(16, 8, 16, 8);
        buyutBtn.setOnClickListener(v -> {
            TextView dialogTv = new TextView(this);
            dialogTv.setText(renklendirKod(kodTrim, bulgular), TextView.BufferType.SPANNABLE);
            dialogTv.setTypeface(Typeface.MONOSPACE);
            dialogTv.setTextSize(15);
            dialogTv.setTextColor(Color.rgb(35, 48, 64));
            dialogTv.setPadding(24, 24, 24, 24);
            dialogTv.setTextIsSelectable(true);

            ScrollView scroll = new ScrollView(this);
            scroll.addView(dialogTv);

            new AlertDialog.Builder(this)
                    .setTitle("Kod")
                    .setView(scroll)
                    .setPositiveButton("Kapat", null)
                    .show();
        });

        baslikSatiri.addView(dilEtiketi);
        baslikSatiri.addView(kopyalaBtn);
        baslikSatiri.addView(buyutBtn);

        TextView tv = new TextView(this);
        tv.setText(renklendirKod(kodTrim, bulgular), TextView.BufferType.SPANNABLE);
        tv.setTextSize(13);
        tv.setTextColor(Color.rgb(35, 48, 64));
        tv.setTypeface(Typeface.MONOSPACE);
        tv.setTextIsSelectable(true);

        disKutu.addView(baslikSatiri);

        if (bulgular != null && bulgular.length() > 0) {
            TextView bulguOzeti = new TextView(this);
            StringBuilder ozetMetni = new StringBuilder();

            for (int i = 0; i < bulgular.length(); i++) {
                JSONObject b = bulgular.optJSONObject(i);
                if (b == null) continue;

                if (ozetMetni.length() > 0) ozetMetni.append("\n");
                ozetMetni.append("● Satır ")
                        .append(b.optInt("satir", 0))
                        .append(" · ")
                        .append(b.optString("mesaj", b.optString("tur", "Kod bulgusu")));
            }

            if (ozetMetni.length() > 0) {
                bulguOzeti.setText(ozetMetni.toString());
                bulguOzeti.setTextSize(12);
                bulguOzeti.setTextColor(Color.rgb(176, 78, 45));
                bulguOzeti.setPadding(12, 8, 12, 10);
                disKutu.addView(bulguOzeti);
            }
        }

        disKutu.addView(tv);

        return disKutu;
    }


    private boolean superLigPuanKartlariEkle(LinearLayout kutu, String metin) {
        if (metin == null
                || !metin.contains("SÜPER LİG PUAN DURUMU")) {
            return false;
        }

        java.util.ArrayList<String[]> takimlar = new java.util.ArrayList<>();

        for (String satir : metin.split("\\n")) {
            String temiz = satir.trim();

            if (temiz.startsWith("TAKIM|")) {
                String[] alanlar = temiz.split("\\|", -1);
                if (alanlar.length >= 11) {
                    takimlar.add(new String[]{
                            alanlar[1], alanlar[2], alanlar[10],
                            alanlar[3], alanlar[4], alanlar[5],
                            alanlar[6], alanlar[7], alanlar[8], alanlar[9]
                    });
                }
            } else {
                java.util.regex.Matcher m =
                        java.util.regex.Pattern.compile(
                                "^(\\d+)\\.\\s+(.+?)\\s+—\\s+(\\d+)\\s+puan$"
                        ).matcher(temiz);

                if (m.matches()) {
                    takimlar.add(new String[]{
                            m.group(1), m.group(2), m.group(3),
                            "", "", "", "", "", "", ""
                    });
                }
            }
        }

        if (takimlar.isEmpty()) return false;

        final float yogunluk = getResources().getDisplayMetrics().density;
        final int dp = (int) (yogunluk + 0.5f);
        final int antrasit = Color.rgb(231, 244, 232);

        TextView baslik = new TextView(this);
        baslik.setText("🏆  SÜPER LİG PUAN DURUMU");
        baslik.setTextSize(18);
        baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        baslik.setTextColor(Color.rgb(35, 48, 65));
        baslik.setPadding(0, 4 * dp, 0, 12 * dp);
        kutu.addView(baslik);

        android.widget.HorizontalScrollView kaydir =
                new android.widget.HorizontalScrollView(this);
        kaydir.setHorizontalScrollBarEnabled(false);
        kaydir.setFillViewport(true);

        LinearLayout tablo = new LinearLayout(this);
        tablo.setOrientation(LinearLayout.VERTICAL);
        tablo.setBackgroundColor(antrasit);
        tablo.setPadding(5 * dp, 5 * dp, 5 * dp, 5 * dp);

        String[] basliklar = {"BÖLGE", "SIRA", "TAKIM", "O", "G", "B", "M", "AG", "YG", "AV", "P"};
        int[] genislikler = {62, 38, 150, 34, 34, 34, 34, 38, 38, 38, 46};

        LinearLayout baslikSatiri = new LinearLayout(this);
        baslikSatiri.setOrientation(LinearLayout.HORIZONTAL);
        baslikSatiri.setGravity(android.view.Gravity.CENTER_VERTICAL);
        baslikSatiri.setBackgroundColor(Color.rgb(224, 232, 241));

        for (int i = 0; i < basliklar.length; i++) {
            TextView hucre = new TextView(this);
            hucre.setText(basliklar[i]);
            hucre.setTextSize(10);
            hucre.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            hucre.setTextColor(Color.rgb(48, 64, 82));
            hucre.setGravity(android.view.Gravity.CENTER);
            hucre.setPadding(2 * dp, 11 * dp, 2 * dp, 11 * dp);
            baslikSatiri.addView(hucre, new LinearLayout.LayoutParams(
                    genislikler[i] * dp,
                    LinearLayout.LayoutParams.WRAP_CONTENT));
        }
        tablo.addView(baslikSatiri);

        for (String[] takim : takimlar) {
            int sira;
            try {
                sira = Integer.parseInt(takim[0]);
            } catch (Exception e) {
                continue;
            }

            LinearLayout satir = new LinearLayout(this);
            satir.setOrientation(LinearLayout.HORIZONTAL);
            satir.setGravity(android.view.Gravity.CENTER_VERTICAL);

            int satirRengi = Color.rgb(248, 250, 252);
            if (sira == 1) {
                satirRengi = Color.rgb(255, 241, 204);
            } else if (sira == 2) {
                satirRengi = Color.rgb(226, 240, 248);
            } else if (sira == 3) {
                satirRengi = Color.rgb(247, 232, 223);
            } else if (sira >= Math.max(16, takimlar.size() - 2)) {
                satirRengi = Color.rgb(255, 229, 229);
            }
            satir.setBackgroundColor(satirRengi);

            String bolge = sira <= 3 ? "ZİRVE"
                    : sira > takimlar.size() - 3 ? "DÜŞME" : "LİG";
            TextView bolgeHucre = new TextView(this);
            bolgeHucre.setText(bolge);
            bolgeHucre.setTextSize(8);
            bolgeHucre.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            bolgeHucre.setTextColor(sira <= 3
                    ? Color.rgb(35, 105, 65)
                    : sira > takimlar.size() - 3
                    ? Color.rgb(170, 45, 45) : Color.rgb(85, 96, 108));
            bolgeHucre.setGravity(android.view.Gravity.CENTER);
            satir.addView(bolgeHucre, new LinearLayout.LayoutParams(
                    genislikler[0] * dp, 42 * dp));

            TextView siraHucre = new TextView(this);
            siraHucre.setText(String.valueOf(sira));
            siraHucre.setTextSize(12);
            siraHucre.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            siraHucre.setTextColor(Color.rgb(35, 48, 65));
            siraHucre.setGravity(android.view.Gravity.CENTER);
            satir.addView(siraHucre, new LinearLayout.LayoutParams(
                    genislikler[1] * dp, 42 * dp));

            LinearLayout takimHucre = new LinearLayout(this);
            takimHucre.setOrientation(LinearLayout.HORIZONTAL);
            takimHucre.setGravity(android.view.Gravity.CENTER_VERTICAL);
            takimHucre.setPadding(3 * dp, 0, 3 * dp, 0);

            String ad = takim[1] == null ? "" : takim[1].trim();
            String kucukAd = ad.toLowerCase(java.util.Locale.ROOT)
                        .replaceAll("\\p{M}+", "")
                    .replace("ı", "i").replace("ş", "s")
                    .replace("ğ", "g").replace("ü", "u")
                    .replace("ö", "o").replace("ç", "c");

            String logoAdi = null;
            if (kucukAd.contains("galatasaray")) logoAdi = "logo_galatasaray";
            else if (kucukAd.contains("trabzon")) logoAdi = "logo_trabzonspor";
            else if (kucukAd.contains("besiktas")) logoAdi = "logo_besiktas";
            else if (kucukAd.contains("amed")) logoAdi = "logo_amed";
            else if (kucukAd.contains("kasimpasa")) logoAdi = "logo_kasimpasa";
            else if (kucukAd.contains("fenerbahce")) logoAdi = "logo_fenerbahce";
            else if (kucukAd.contains("kocaeli")) logoAdi = "logo_kocaelispor";
            else if (kucukAd.contains("goztepe")) logoAdi = "logo_goztepe";
            else if (kucukAd.contains("basaksehir")) logoAdi = "logo_basaksehir";
            else if (kucukAd.contains("rize")) logoAdi = "logo_rizespor";
            else if (kucukAd.contains("corum")) logoAdi = "logo_corum";
            else if (kucukAd.contains("genclerbirligi")) logoAdi = "logo_genclerbirligi";
            else if (kucukAd.contains("erzurum")) logoAdi = "logo_erzurumspor";
            else if (kucukAd.contains("alanya")) logoAdi = "logo_alanyaspor";
            else if (kucukAd.contains("konya")) logoAdi = "logo_konyaspor";
            else if (kucukAd.contains("gaziantep")) logoAdi = "logo_gaziantep_fk";
            else if (kucukAd.contains("samsun")) logoAdi = "logo_samsunspor";
            else if (kucukAd.contains("eyup")) logoAdi = "logo_eyupspor";

            android.widget.ImageView logo = new android.widget.ImageView(this);
            if (logoAdi != null) {
                int logoId = getResources().getIdentifier(
                        logoAdi, "drawable", getPackageName());
                if (logoId != 0) {
                    logo.setImageResource(logoId);
                }
            }
            logo.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
            takimHucre.addView(logo, new LinearLayout.LayoutParams(
                    25 * dp, 25 * dp));

            TextView takimAdi = new TextView(this);
            takimAdi.setText(ad);
            takimAdi.setTextSize(11);
            takimAdi.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            takimAdi.setTextColor(Color.rgb(35, 48, 65));
            takimAdi.setSingleLine(true);
            takimAdi.setEllipsize(android.text.TextUtils.TruncateAt.END);
            takimAdi.setPadding(5 * dp, 0, 2 * dp, 0);
            takimHucre.addView(takimAdi, new LinearLayout.LayoutParams(
                    0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

            satir.addView(takimHucre, new LinearLayout.LayoutParams(
                    genislikler[2] * dp, 42 * dp));

            String[] degerler = {
                    takim[3], takim[4], takim[5], takim[6],
                    takim[7], takim[8], takim[9], takim[2]
            };

            for (int i = 0; i < degerler.length; i++) {
                TextView hucre = new TextView(this);
                hucre.setText(degerler[i] == null || degerler[i].isEmpty()
                        ? "-" : degerler[i]);
                hucre.setTextSize(i == 7 ? 12 : 11);
                hucre.setTypeface(Typeface.DEFAULT,
                        i == 7 ? Typeface.BOLD : Typeface.NORMAL);
                hucre.setTextColor(i == 7
                        ? Color.rgb(156, 100, 18)
                        : Color.rgb(55, 67, 82));
                hucre.setGravity(android.view.Gravity.CENTER);
                satir.addView(hucre, new LinearLayout.LayoutParams(
                        genislikler[i + 3] * dp, 42 * dp));
            }

            tablo.addView(satir);

            android.view.View ayirici = new android.view.View(this);
            ayirici.setBackgroundColor(Color.rgb(220, 227, 235));
            tablo.addView(ayirici, new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, 1));
        }

        kaydir.addView(tablo);
        kutu.addView(kaydir, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        return true;
    }

    private boolean voleybolSonucKartlariEkle(LinearLayout kutu, String metin) {
        if (!metin.contains("TVF RESMÎ SON VOLEYBOL SONUÇLARI")) {
            return false;
        }

        TextView baslik = new TextView(this);
        baslik.setText("🏐 VOLEYBOL MAÇ SONUÇLARI");
        baslik.setTextSize(18);
        baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        baslik.setTextColor(Color.rgb(25, 65, 115));
        baslik.setPadding(0, 0, 0, 12);
        kutu.addView(baslik);

        String ev = null, deplasman = null, lig = "", setler = "", tarihSaat = "";
        java.util.regex.Pattern skorDeseni = java.util.regex.Pattern.compile(
                "^\\*\\*(.+?)\\s+(\\d+)-(\\d+)\\s+(.+?)\\*\\*$"
        );

        for (String satir : metin.split("\\n")) {
            String temiz = satir.trim();
            java.util.regex.Matcher eslesme = skorDeseni.matcher(temiz);

            if (eslesme.matches()) {
                if (ev != null) {
                    voleybolKartEkle(kutu, ev, deplasman, lig, setler, tarihSaat);
                }
                ev = eslesme.group(1).trim() + "  " + eslesme.group(2);
                deplasman = eslesme.group(4).trim() + "  " + eslesme.group(3);
                lig = "";
                setler = "";
                tarihSaat = "";
            } else if (ev != null && temiz.startsWith("📅 ")
                    && temiz.contains("🕓")) {
                tarihSaat = temiz;
            } else if (ev != null && temiz.startsWith("_") && temiz.endsWith("_")) {
                lig = temiz.substring(1, temiz.length() - 1);
            } else if (ev != null && temiz.startsWith("Setler:")) {
                setler = temiz;
            }
        }

        if (ev == null) return false;
        voleybolKartEkle(kutu, ev, deplasman, lig, setler, tarihSaat);
        return true;
    }

    private void voleybolKartEkle(
            LinearLayout kutu, String ev, String deplasman, String lig,
            String setler, String tarihSaat) {
        LinearLayout kart = new LinearLayout(this);
        kart.setOrientation(LinearLayout.VERTICAL);
        kart.setPadding(16, 14, 16, 14);

        android.graphics.drawable.GradientDrawable arkaPlan =
                new android.graphics.drawable.GradientDrawable();
        arkaPlan.setColor(Color.rgb(231, 244, 232));
        arkaPlan.setCornerRadius(18);
        arkaPlan.setStroke(1, Color.rgb(187, 216, 192));
        kart.setBackground(arkaPlan);

        LinearLayout satir = new LinearLayout(this);
        satir.setOrientation(LinearLayout.HORIZONTAL);
        satir.setGravity(android.view.Gravity.CENTER_VERTICAL);

        String evAdi = ev.replaceFirst("\\s+\\d+$", "");
        String deplasmanAdi = deplasman.replaceFirst("\\s+\\d+$", "");
        String skor = ev.substring(ev.lastIndexOf(' ') + 1) + "–"
                + deplasman.substring(deplasman.lastIndexOf(' ') + 1);

        TextView takimlar = new TextView(this);
        takimlar.setText(evAdi + "\n" + deplasmanAdi);
        takimlar.setTextSize(15);
        takimlar.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        takimlar.setTextColor(Color.rgb(35, 45, 60));
        takimlar.setLineSpacing(5, 1f);
        satir.addView(takimlar, new LinearLayout.LayoutParams(
                0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        TextView skorYazisi = new TextView(this);
        skorYazisi.setText(skor);
        skorYazisi.setTextSize(23);
        skorYazisi.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        skorYazisi.setTextColor(Color.rgb(180, 30, 45));
        skorYazisi.setGravity(android.view.Gravity.END | android.view.Gravity.CENTER_VERTICAL);
        satir.addView(skorYazisi, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT));

        kart.addView(satir);

        if (!tarihSaat.isEmpty()) {
            TextView tarihYazisi = new TextView(this);
            tarihYazisi.setText(tarihSaat);
            tarihYazisi.setTextSize(13);
            tarihYazisi.setTextColor(Color.rgb(65, 90, 120));
            tarihYazisi.setPadding(0, 7, 0, 0);
            kart.addView(tarihYazisi);
        }

        if (!lig.isEmpty()) {
            TextView ligYazisi = new TextView(this);
            ligYazisi.setText(lig);
            ligYazisi.setTextSize(12);
            ligYazisi.setTextColor(Color.rgb(90, 100, 115));
            ligYazisi.setPadding(0, 8, 0, 0);
            kart.addView(ligYazisi);
        }

        if (!setler.isEmpty()) {
            TextView setYazisi = new TextView(this);
            setYazisi.setText(setler);
            setYazisi.setTextSize(13);
            setYazisi.setTextColor(Color.rgb(45, 95, 145));
            setYazisi.setPadding(0, 5, 0, 0);
            kart.addView(setYazisi);
        }

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = 12;
        kutu.addView(kart, lp);
    }

    private boolean sonucKartiEkle(LinearLayout kutu, String metin) {
        if (metin == null || metin.trim().isEmpty()) return false;

        String alt = metin.toLowerCase(Locale.ROOT).trim();
        if (alt.contains("```")) return false;

        boolean sadeceSayi = alt.matches("(?i)[+-]?\\d[\\d.,]*\\s*(tl)?");
        boolean matematik =
                sadeceSayi
                || ConversationUiPolicy.calculationText(alt)
                || alt.contains("hesap sonucu")
                || alt.contains("indirim")
                || alt.contains("yüzde")
                || alt.matches("(?s).*\\bzam\\b.*")
                || alt.contains("işlem sonucu")
                || (alt.contains("tl") && (alt.contains("=") || alt.contains("×")));

        boolean hata =
                alt.contains("hata")
                || alt.contains("yanlış")
                || alt.contains("başarısız")
                || alt.contains("geçersiz");

        boolean uyari =
                alt.contains("uyarı")
                || alt.contains("dikkat")
                || alt.contains("kontrol edilmeli")
                || alt.contains("emin değil");

        boolean basari =
                alt.contains("başarılı")
                || alt.contains("tamamlandı")
                || alt.contains("doğru sonuç");

        if (!matematik && !hata && !uyari && !basari) return false;

        int arkaPlan;
        int kenarlik;
        int vurgu;
        String baslik;
        String simge;

        if (hata) {
            arkaPlan = Color.rgb(252, 231, 231);
            kenarlik = Color.rgb(220, 85, 85);
            vurgu = Color.rgb(170, 35, 45);
            baslik = "HATA / BAŞARISIZ";
            simge = "✕";
        } else if (uyari || (matematik && alt.matches("(?s).*\\d\\.\\d{6,}.*"))) {
            arkaPlan = Color.rgb(252, 231, 231);
            kenarlik = Color.rgb(224, 157, 55);
            vurgu = Color.rgb(151, 91, 20);
            baslik = matematik ? "HESAPLAMA - HASSASİYET UYARISI" : "DİKKAT / UYARI";
            simge = "⚠";
        } else if (basari) {
            arkaPlan = Color.rgb(235, 249, 239);
            kenarlik = Color.rgb(67, 164, 104);
            vurgu = Color.rgb(35, 119, 69);
            baslik = "BAŞARILI";
            simge = "✓";
        } else {
            arkaPlan = Color.rgb(239, 232, 250);
            kenarlik = Color.rgb(207, 190, 230);
            vurgu = Color.rgb(96, 68, 132);
            baslik = "HESAPLAMA SONUCU";
            simge = "∑";
        }

        float yogunluk = getResources().getDisplayMetrics().density;
        int bosluk = (int) (12 * yogunluk + 0.5f);

        LinearLayout kart = new LinearLayout(this);
        kart.setOrientation(LinearLayout.VERTICAL);
        kart.setPadding(bosluk, bosluk, bosluk, bosluk);
        kart.setBackground(yuvarlakArkaPlan(arkaPlan, kenarlik, 14));

        TextView baslikTv = new TextView(this);
        baslikTv.setText(simge + "  " + baslik);
        baslikTv.setTextSize(12);
        baslikTv.setTypeface(Typeface.create("sans-serif-medium", Typeface.BOLD));
        baslikTv.setTextColor(vurgu);
        baslikTv.setPadding(0, 0, 0, (int) (7 * yogunluk));
        kart.addView(baslikTv);

        TextView sonucTv = normalMetinOlustur(metin.trim());
        sonucTv.setTextColor(Color.rgb(42, 53, 65));
        kart.addView(sonucTv);

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        lp.bottomMargin = (int) (10 * yogunluk);
        kutu.addView(kart, lp);
        return true;
    }

    private void mesajIcerigiEkle(LinearLayout kutu, String metin) {
        mesajIcerigiEkle(kutu, metin, null);
    }

    private void mesajIcerigiEkle(LinearLayout kutu, String metin, JSONArray bulgular) {
        if (superLigPuanKartlariEkle(kutu, metin)) return;
        if (voleybolSonucKartlariEkle(kutu, metin)) return;
        if (sonucKartiEkle(kutu, metin)) return;
        Pattern blockPattern = Pattern.compile("```([a-zA-Z0-9_+.-]*)\\n([\\s\\S]*?)```");
        Matcher blockMatcher = blockPattern.matcher(metin);

        int sonBitis = 0;

        boolean bulgularUygulandi = false;
        while (blockMatcher.find()) {
            int start = blockMatcher.start();
            int end = blockMatcher.end();

            if (start > sonBitis) {
                String normalMetin = metin.substring(sonBitis, start);
                if (!normalMetin.trim().isEmpty()) {
                    uzunMetinOlustur(kutu, normalMetin);
                }
            }

            String dil = blockMatcher.group(1).toLowerCase(java.util.Locale.ROOT);
            String kodMetni = blockMatcher.group(2);
            boolean pythonKodu = dil.equals("python") || dil.equals("py") || dil.isEmpty();
            JSONArray aktarilacakBulgular =
                    (!bulgularUygulandi && pythonKodu) ? bulgular : null;
            if (aktarilacakBulgular != null && aktarilacakBulgular.length() > 0) {
                bulgularUygulandi = true;
            }
            kutu.addView(kodKutusuOlustur(kodMetni, aktarilacakBulgular));

            sonBitis = end;
        }

        if (sonBitis < metin.length()) {
            String kalan = metin.substring(sonBitis);
            if (!kalan.trim().isEmpty()) {
                uzunMetinOlustur(kutu, kalan);
            }
        }
    }

    private void icerikleriGuvenliEkle(LinearLayout kutu, String metin) {
        icerikleriGuvenliEkle(kutu, metin, null);
    }

    private void icerikleriGuvenliEkle(LinearLayout kutu, String metin, JSONArray bulgular) {
        // Puan tablosu tek parça işlenmeli; önizleme kesmesi satırları
        // bölerse özel renkli tablo görünümü devreye girmeyebilir.
        if (metin != null && metin.contains("SÜPER LİG PUAN DURUMU")) {
            mesajIcerigiEkle(kutu, metin, bulgular);
            return;
        }

        final int esik = 1500;
        final int onizlemeHedefi = 600;

        if (metin.length() <= esik) {
            mesajIcerigiEkle(kutu, metin, bulgular);
            return;
        }

        int kes = metin.lastIndexOf(" ", onizlemeHedefi);
        if (kes < 300) {
            kes = onizlemeHedefi;
        }

        int fenceSayisi = 0;
        int aranan = 0;
        while (true) {
            int bulunan = metin.indexOf("```", aranan);
            if (bulunan == -1 || bulunan >= kes) {
                break;
            }
            fenceSayisi++;
            aranan = bulunan + 3;
        }

        if (fenceSayisi % 2 != 0) {
            int kapanis = metin.indexOf("```", kes);
            if (kapanis != -1) {
                kes = kapanis + 3;
            } else {
                kes = metin.length();
            }
        }

        final int kesFinal = Math.min(kes, metin.length());
        final String kisaMetin = metin.substring(0, kesFinal).trim();
        final String tamMetin = metin;

        if (kesFinal >= metin.length()) {
            mesajIcerigiEkle(kutu, metin, bulgular);
            return;
        }

        final LinearLayout alan = new LinearLayout(this);
        alan.setOrientation(LinearLayout.VERTICAL);

        final TextView devamBtn = new TextView(this);
        devamBtn.setText("Daha fazlasını göster");
        devamBtn.setTextSize(14);
        devamBtn.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        devamBtn.setTextColor(Color.rgb(39, 103, 120));
        devamBtn.setGravity(Gravity.CENTER);
        devamBtn.setPadding(18, 14, 18, 14);

        GradientDrawable kenarlik = new GradientDrawable();
        kenarlik.setColor(Color.TRANSPARENT);
        kenarlik.setStroke(2, Color.rgb(177, 205, 211));
        kenarlik.setCornerRadius(24);
        devamBtn.setBackground(kenarlik);

        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        btnLp.gravity = Gravity.CENTER_HORIZONTAL;
        btnLp.setMargins(0, 12, 0, 4);
        devamBtn.setLayoutParams(btnLp);

        mesajIcerigiEkle(alan, kisaMetin, bulgular);
        alan.addView(devamBtn);

        devamBtn.setOnClickListener(v -> {
            boolean acik = "Daha azını göster".contentEquals(devamBtn.getText());
            alan.removeAllViews();

            if (!acik) {
                mesajIcerigiEkle(alan, tamMetin, bulgular);
                alan.addView(devamBtn);
                devamBtn.setText("Daha azını göster");
            } else {
                mesajIcerigiEkle(alan, kisaMetin, bulgular);
                alan.addView(devamBtn);
                devamBtn.setText("Daha fazlasını göster");
            }
        });

        kutu.addView(alan);
    }

    private boolean gorselAramasiUygunMu(String soru, String cevap) {
        if (soru == null || cevap == null) return false;

        // Spor sonuçlarına genel görsel araması ekleme.
        if (sporCevabiMi(soru) || sporCevabiMi(cevap)) return false;

        return ConversationUiPolicy.explicitImages(soru);
    }

    private void sunucuGalerisiniGetir(
            LinearLayout kart, String soru, String cevap,
            String sohbetId, String mesajId) {

        TextView durum = new TextView(this);
        durum.setText("Görseller araştırılıyor...");
        durum.setTextSize(12);
        durum.setTextColor(Color.GRAY);
        kart.addView(durum);

        gorselExecutor.execute(() -> {
            HttpURLConnection baglanti = null;
            JSONArray sonuc = new JSONArray();
            JSONArray kayitlar = new JSONArray();
            boolean basarili = false;

            try {
                URL url = new URL(
                        new URL(API_URL), "/api/gorseller");

                baglanti = (HttpURLConnection)
                        url.openConnection();

                baglanti.setRequestMethod("POST");
                baglanti.setConnectTimeout(10000);
                baglanti.setReadTimeout(30000);
                baglanti.setDoOutput(true);
                baglanti.setRequestProperty(
                        "Content-Type",
                        "application/json; charset=UTF-8");

                JSONObject body = new JSONObject();
                body.put("message", soru);
                body.put("answer", cevap == null ? "" :
                        cevap.substring(0, Math.min(
                                cevap.length(), 20000)));

                try (OutputStream out =
                             baglanti.getOutputStream()) {
                    out.write(body.toString().getBytes(
                            StandardCharsets.UTF_8));
                }

                if (baglanti.getResponseCode() == 200) {
                    StringBuilder metin = new StringBuilder();

                    try (BufferedReader reader =
                                 new BufferedReader(
                                     new InputStreamReader(
                                         baglanti.getInputStream(),
                                         StandardCharsets.UTF_8))) {

                        String satir;
                        while ((satir = reader.readLine()) != null) {
                            metin.append(satir);
                        }
                    }

                    JSONObject json =
                            new JSONObject(metin.toString());

                    basarili = json.optBoolean("ok", false);

                    JSONArray images =
                            json.optJSONArray("images");

                    java.util.Set<String> adresler =
                            new java.util.HashSet<>();

                    if (basarili && images != null) {
                        for (int i = 0;
                             i < images.length() && sonuc.length() < 4;
                             i++) {

                            JSONObject item =
                                    images.optJSONObject(i);

                            if (item == null) continue;

                            String adres =
                                    item.optString("url", "");

                            Uri uri = Uri.parse(adres);

                            String host = uri.getHost() == null
                                    ? ""
                                    : uri.getHost().toLowerCase(
                                            Locale.ROOT);

                            boolean wiki =
                                    "upload.wikimedia.org".equals(host)
                                    || "thumb.wikimedia.org".equals(host);

                            boolean bing =
                                    host.endsWith(".mm.bing.net");

                            boolean nasa = AstronomyImagePolicy.isPreview(adres);

                            if (!"https".equalsIgnoreCase(uri.getScheme())
                                    || (!wiki && !bing && !nasa)
                                    || !adresler.add(adres)) {
                                continue;
                            }

                            JSONObject gorsel =
                                    new JSONObject(item.toString());

                            gorsel.put("type", "image");
                            sonuc.put(gorsel);

                            JSONObject kayit = new JSONObject();

                            kayit.put("title", item.optString(
                                    "name", item.optString(
                                            "title", "Konu görseli")));

                            kayit.put("thumb", adres);
                            kayit.put("original", adres);
                            String kaynak = item.optString("source", "");
                            kayit.put("source", nasa
                                    ? (AstronomyImagePolicy.sourceMatchesPreview(adres, kaynak) ? kaynak : adres)
                                    : adres);
                            kayit.put("category",
                                    nasa ? "NASA" : (wiki ? "Wikimedia" : "Bing"));

                            kayitlar.put(kayit);
                        }
                    }
                }

                if (kayitlar.length() > 0) {
                    boolean kaydedildi = mesajaGaleriKaydet(
                            sohbetId, mesajId, kayitlar);

                    android.util.Log.i(
                            "EagleGorsel",
                            "Sunucu galerisi kaydedildi: "
                            + kaydedildi);
                }

            } catch (Exception e) {
                android.util.Log.e(
                        "EagleGorsel",
                        "Sunucu galerisi alinamadi", e);
            } finally {
                if (baglanti != null) {
                    baglanti.disconnect();
                }
            }

            final JSONArray gorseller = sonuc;
            final boolean istekBasarili = basarili;

            runOnUiThread(() -> {
                if (isFinishing() || isDestroyed()
                        || kart.getParent() == null) return;

                kart.removeView(durum);

                if (gorseller.length() > 0) {
                    tmdbGorselleriEkle(kart, gorseller);
                } else {
                    gorselDurumunuGoster(
                            kart,
                            istekBasarili
                                ? "Uygun görsel bulunamadı."
                                : "Görseller yüklenemedi.");
                }
            });
        });
    }

    private void commonsGorselleriEkle(
            LinearLayout kart, String soru, String cevap,
            String sohbetId, String mesajId) {
        android.util.Log.i("EagleGorsel", "1 - Görsel araması çağrıldı: " + soru);
        gorselExecutor.execute(() -> {
            HttpURLConnection baglanti = null;
            try {
                // Backend'in doğrulanmış orijinal görselini Commons aramasından önce kullan.
                if (cevap != null) {
                    java.util.regex.Matcher dogrudan = java.util.regex.Pattern
                            .compile("(?i)Görsel\\s*:\\s*(https://upload\\.wikimedia\\.org/[^\\s|<>\"']+)")
                            .matcher(cevap);

                    if (dogrudan.find()) {
                        String adres = dogrudan.group(1).trim();
                        android.net.Uri uri = android.net.Uri.parse(adres);

                        if ("https".equalsIgnoreCase(uri.getScheme())
                                && ("upload.wikimedia.org".equalsIgnoreCase(uri.getHost())
                                || "thumb.wikimedia.org".equalsIgnoreCase(uri.getHost()))) {
                            android.util.Log.i("EagleGorsel",
                                    "Orijinal backend görseli doğrudan kullanılacak.");
                            dogrudanWikimediaGorseliEkle(
                                    kart, adres, sohbetId, mesajId);
                            return;
                        }
                    }
                }

                // Sorudaki istek kalıplarını ve Türkçe hâl eklerini temizle.
                // Böylece "Adana'yı tanıtır mısın?" -> "Adana" olur.
                // Orijinal harfleri koru. Özellikle "İzmir" kelimesi
                // Locale.ROOT ile küçük harfe çevrilince birleşen nokta
                // karakteri içerir; onu harf dışı sayıp silmek "zmir" hatası üretirdi.
                String hamKonu = soru == null ? "" : soru.trim();

                if (hamKonu.length() > 120) {
                    int konuSiniri = -1;
                    char[] ayiricilar = {'(', ',', ':', '.', '\n'};
                    for (char ayirici : ayiricilar) {
                        int konum = hamKonu.indexOf(ayirici);
                        if (konum > 0 && konum < 100
                                && (konuSiniri < 0 || konum < konuSiniri)) {
                            konuSiniri = konum;
                        }
                    }
                    if (konuSiniri > 0) {
                        String kisaKonu = hamKonu.substring(0, konuSiniri).trim();
                        if (!kisaKonu.isEmpty() && kisaKonu.split("\\s+").length <= 4) {
                            hamKonu = kisaKonu;
                        }
                    }
                }
                hamKonu = hamKonu.replaceAll("[^\\p{L}\\p{M}\\p{N}]+", " ").trim();
                String[] durKelimeler = {
                        "bilgi", "ver", "verir", "misin", "misiniz", "mi", "mu", "mı", "mü",
                        "hakkinda", "nedir", "kimdir", "anlat", "tanit", "goster",
                        "gosterir", "resim", "resimleri", "fotograf", "fotograflari",
                        "lutfen", "ile", "icin", "ve", "bir", "bana", "lazim",
                        "yi", "yı", "yu", "yü", "nin", "nın", "nun", "nün",
                        "den", "dan", "de", "da", "ye", "ya", "e", "a", "i", "in",
                        "dizi", "dizisi", "dizisinin", "dizisini", "dizisinde",
                        "diziden", "diziye", "diziler", "dizileri"
                };
                java.util.Set<String> durSet = new java.util.HashSet<>(java.util.Arrays.asList(durKelimeler));
                StringBuilder konuBuilder = new StringBuilder();
                for (String kelime : hamKonu.split("\\s+")) {
                    String normalizeKelime = java.text.Normalizer.normalize(
                            kelime.toLowerCase(Locale.ROOT), java.text.Normalizer.Form.NFD)
                            .replaceAll("\\p{M}+", "")
                            .replace('ı', 'i').replace('ş', 's').replace('ğ', 'g')
                            .replace('ü', 'u').replace('ö', 'o').replace('ç', 'c');
                    // Çok kelimeli özel adlarda tek harfli parçaları da koru (X Files gibi).
                    if ((normalizeKelime.length() < 2
                            && hamKonu.split("\\s+").length <= 1)
                            || durSet.contains(normalizeKelime)) continue;
                    if (konuBuilder.length() > 0) konuBuilder.append(' ');
                    konuBuilder.append(kelime);
                }
                String konu = konuBuilder.toString().trim();

// Cevabın başında "Gizli Dosyalar (The X-Files)" gibi
// alternatif bir eser adı varsa Wikimedia aramasında onu da kullan.
if (cevap != null && !konu.isEmpty()) {
    String ilkSatir = cevap.substring(0, Math.min(cevap.length(), 2000));
    java.util.regex.Matcher alternatif = java.util.regex.Pattern
            .compile("(?s)\\(([^()]{2,100})\\)")
            .matcher(ilkSatir);

    if (alternatif.find()) {
        String aday = alternatif.group(1).trim();

        String ilkSatirNorm = java.text.Normalizer.normalize(
                ilkSatir.toLowerCase(Locale.ROOT),
                java.text.Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "")
                .replace('ı', 'i')
                .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();

        String konuNormKontrol = java.text.Normalizer.normalize(
                konu.toLowerCase(Locale.ROOT),
                java.text.Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "")
                .replace('ı', 'i')
                .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();

        String adayNorm = java.text.Normalizer.normalize(
                aday.toLowerCase(Locale.ROOT),
                java.text.Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "")
                .replace('ı', 'i')
                .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();

        if (!adayNorm.isEmpty()
                && ilkSatirNorm.contains(konuNormKontrol)
                && !adayNorm.equals(konuNormKontrol)
                && aday.matches("(?s).*\\p{L}.*")) {
            android.util.Log.i("EagleGorsel",
                    "Alternatif konu adı bulundu: " + aday);
            konu = aday;
        }
    }
}
                if (konu.length() < 2) {
                    android.util.Log.w("EagleGorsel", "Arama konusu çıkarılamadı: " + soru);
                    return;
                }
                android.util.Log.i("EagleGorsel", "Temizlenen görsel konusu: " + konu);

                // Konuyu genel biçimde koru; şehir ve ülke listesi kullanma.
                String sorgu = URLEncoder.encode(konu, "UTF-8");
                String api = "https://commons.wikimedia.org/w/api.php"
                        + "?action=query&generator=search&gsrnamespace=6&gsrlimit=40"
                        + "&gsrsearch=" + sorgu
                        + "&prop=imageinfo&iiprop=url%7Cmime%7Cextmetadata&iiurlwidth=640&format=json";

                URL url = new URL(api);
                baglanti = (HttpURLConnection) url.openConnection();
                baglanti.setConnectTimeout(7000);
                baglanti.setReadTimeout(9000);
                baglanti.setRequestProperty("User-Agent", "EagleAI-Android/1.0 (Wikimedia Commons image preview)");
                baglanti.setRequestProperty("Accept", "application/json");
                int httpKod = baglanti.getResponseCode();
                android.util.Log.i("EagleGorsel", "2 - Wikimedia HTTP: " + httpKod);
                if (httpKod != HttpURLConnection.HTTP_OK) {
                    gorselDurumunuGoster(kart, "Görseller şu anda alınamadı (HTTP " + httpKod + ").");
                    return;
                }

                StringBuilder jsonMetni = new StringBuilder();
                try (InputStream in = baglanti.getInputStream();
                     BufferedReader r = new BufferedReader(
                             new InputStreamReader(in, StandardCharsets.UTF_8))) {
                    String satir;
                    while ((satir = r.readLine()) != null) jsonMetni.append(satir);
                }

                String hamJson = jsonMetni.toString().trim();
if (hamJson.startsWith("\uFEFF")) {
    hamJson = hamJson.substring(1);
}
if (hamJson.isEmpty()) {
    throw new IOException("Wikimedia boş yanıt döndürdü.");
}

JSONObject kok;
try {
    kok = new JSONObject(hamJson);
} catch (org.json.JSONException jsonHata) {
    String onizleme = hamJson.substring(0, Math.min(180, hamJson.length()))
            .replace('\n', ' ').replace('\r', ' ');
    throw new IOException(
            "JSON okunamadı. Uzunluk=" + hamJson.length()
                    + " Yanıt=" + onizleme,
            jsonHata
    );
}
                JSONObject apiHata = kok.optJSONObject("error");
                if (apiHata != null) {
                    String hataMetni = apiHata.optString("info", "Wikimedia arama hatası");
                    android.util.Log.e("EagleGorsel", hataMetni);
                    gorselDurumunuGoster(kart, "Görsel araması tamamlanamadı: " + hataMetni);
                    return;
                }
                JSONObject query = kok.optJSONObject("query");
                JSONObject pages = query == null ? null : query.optJSONObject("pages");
                android.util.Log.i("EagleGorsel", "3 - API sayfa sayısı: "
                        + (pages == null ? 0 : pages.length()));

                // Arama konusunu ve dosya başlıklarını aynı biçimde normalleştir.
                String konuNorm = java.text.Normalizer.normalize(
                        konu.toLowerCase(Locale.ROOT),
                        java.text.Normalizer.Form.NFD)
                        .replaceAll("\\p{M}+", "")
                        .replace('ı', 'i')
                        .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();
                String[] kelimeler = konuNorm.split("\\s+");
                List<JSONObject> secilenler = new ArrayList<>();
                // Backend cevabındaki güvenilir Wikimedia görselini öncelikli ekle.
                if (cevap != null) {
                    java.util.regex.Matcher dogrudanGorsel =
                            java.util.regex.Pattern.compile(
                                    "(?i)Görsel\\s*:\\s*(https://upload\\.wikimedia\\.org/[^\\s|<>\"']+)"
                            ).matcher(cevap);

                    if (dogrudanGorsel.find()) {
                        String gorselUrl = dogrudanGorsel.group(1).trim();
                        android.net.Uri gorselUri = android.net.Uri.parse(gorselUrl);

                        if ("https".equalsIgnoreCase(gorselUri.getScheme())
                                && ("upload.wikimedia.org".equalsIgnoreCase(gorselUri.getHost())
                                || "thumb.wikimedia.org".equalsIgnoreCase(gorselUri.getHost()))) {
                            JSONObject dogrudanItem = new JSONObject();
                            dogrudanItem.put("title", konu + " — doğrudan kaynak görseli");
                            dogrudanItem.put("thumb", gorselUrl);
                            dogrudanItem.put("original", gorselUrl);
                            dogrudanItem.put("source", gorselUrl);
                            dogrudanItem.put("category", "diger");
                            dogrudanItem.put("score", 100000);
                            secilenler.add(dogrudanItem);
                            android.util.Log.i("EagleGorsel",
                                    "Backend doğrudan Wikimedia görseli bulundu.");
                        }
                    }
                }

                JSONArray pageIds = pages == null ? new JSONArray() : pages.names();
                if (pageIds == null) pageIds = new JSONArray();

                for (int i = 0; i < pageIds.length(); i++) {
                    JSONObject page = pages.optJSONObject(pageIds.optString(i));
                    if (page == null) continue;


                    String baslik = page.optString("title", "")
                            .replaceFirst("(?i)^File:", "")
                            .replace('_', ' ')
                            .toLowerCase(Locale.ROOT);

                    JSONArray infos = page.optJSONArray("imageinfo");
                    if (infos == null || infos.length() == 0) continue;
                    JSONObject info = infos.optJSONObject(0);
                    if (info == null) continue;

                    // Wikimedia görsel açıklamasını da eşleştirmede kullan.
                    JSONObject ext = info.optJSONObject("extmetadata");
                    JSONObject descObj = ext == null
                            ? null : ext.optJSONObject("ImageDescription");
                    String aciklama = descObj == null
                            ? ""
                            : descObj.optString("value", "")
                                    .replaceAll("<[^>]*>", " ")
                                    .replaceAll("\\s+", " ")
                                    .toLowerCase(Locale.ROOT);

                    String baslikNorm = java.text.Normalizer.normalize(
                            baslik, java.text.Normalizer.Form.NFD)
                            .replaceAll("\\p{M}+", "")
                            .replace('ı', 'i')
                            .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();

                    String aciklamaNorm = java.text.Normalizer.normalize(
                            aciklama, java.text.Normalizer.Form.NFD)
                            .replaceAll("\\p{M}+", "")
                            .replace('ı', 'i')
                            .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();

                    // Boşluklu ve bitişik yazımları birlikte karşılaştır.
                    // Örnek: "X Files" ile "TheX-Files".
                    String konuBitisik = konuNorm.replace(" ", "");
                    String baslikBitisik = baslikNorm.replace(" ", "");
                    String aciklamaBitisik = aciklamaNorm.replace(" ", "");

                    boolean baslikTamEslesme =
                            (" " + baslikNorm + " ").contains(" " + konuNorm + " ")
                            || (!konuBitisik.isEmpty()
                                && baslikBitisik.contains(konuBitisik));

                    boolean aciklamaTamEslesme =
                            (" " + aciklamaNorm + " ").contains(" " + konuNorm + " ")
                            || (!konuBitisik.isEmpty()
                                && aciklamaBitisik.contains(konuBitisik));

                    if (konuNorm.isEmpty()) continue;

                    // Genel konularda başlık ve açıklama birlikte puanlanır.
                    java.util.Set<String> konuKelimeleri =
                            new java.util.HashSet<>(java.util.Arrays.asList(konuNorm.split("\\s+")));
                    int baslikEslesme = 0;
                    int aciklamaEslesme = 0;
                    int toplamEslesme = 0;
                    int gecerliKelime = 0;

                    for (String kelime : konuKelimeleri) {
                        if (kelime.length() < 2) continue;
                        gecerliKelime++;
                        boolean basliktaVar =
                                (" " + baslikNorm + " ").contains(" " + kelime + " ");
                        boolean aciklamadaVar =
                                (" " + aciklamaNorm + " ").contains(" " + kelime + " ");
                        if (basliktaVar) baslikEslesme++;
                        if (aciklamadaVar) aciklamaEslesme++;
                        if (basliktaVar || aciklamadaVar) toplamEslesme++;
                    }

                    int gerekliEslesme = Math.max(1, (gecerliKelime + 1) / 2);
                    if (!baslikTamEslesme && toplamEslesme < gerekliEslesme) continue;

                    int puan = baslikTamEslesme ? 70
                            : toplamEslesme * 15 + baslikEslesme * 5 + aciklamaEslesme * 3;
                    if (aciklamaTamEslesme) puan += 10;

                    if (baslik.matches("(?s).*\\b(map|maps|chart|diagram|"
                            + "drawing|engraving|blueprint)\\b.*")) {
                        puan -= 5;
                    }

                    if (baslik.matches("(?s).*\\b(photo|photograph|view|"
                            + "panorama|skyline|coast|beach)\\b.*")) {
                        puan += 2;
                    }

// Yalnızca görüntü dosyalarını kabul et; ses ve videoları ele.
                    String mime = info.optString("mime", "").toLowerCase(Locale.ROOT);
                    if (!mime.startsWith("image/")) continue;

                    // Başlığı normalize ederek istatistik ve zaman çizelgelerini ele.
                    String baslikFiltre = java.text.Normalizer.normalize(
                            baslik, java.text.Normalizer.Form.NFD)
                            .replaceAll("\\p{M}+", "")
                            .replace('ı', 'i')
                            .replaceAll("[^\\p{L}\\p{N}]+", " ").trim();
                    if (baslikFiltre.matches("(?s).*\\b(audience|audiences|rating|ratings|"
                            + "viewer|viewers|timeline|statistics|statistic|"
                            + "infographic|chart|graph|diagram|"
                            + "soundtrack|audio|theme)\\b.*")) continue;

                    String thumb = info.optString("thumburl", "");
                    if (!thumb.startsWith("https://")) continue;


String turMetni = (baslik + " " + aciklama).toLowerCase(Locale.ROOT);
String kategori = "diger";

if (turMetni.matches("(?s).*\\b(waterfall|waterfalls|cascade|falls)\\b.*")) {
    kategori = "selale";
} else if (turMetni.matches("(?s).*\\b(glacier|glaciers|iceberg|icefield)\\b.*")) {
    kategori = "buzul";
} else if (turMetni.matches("(?s).*\\b(volcano|volcanic|geyser|crater)\\b.*")) {
    kategori = "volkan";
} else if (turMetni.matches("(?s).*\\b(coast|coastal|beach|shore|seaside)\\b.*")) {
    kategori = "kiyi";
} else if (turMetni.matches("(?s).*\\b(city|town|urban|skyline|capital|street)\\b.*")) {
    kategori = "sehir";
} else if (turMetni.matches("(?s).*\\b(architecture|building|church|house|cathedral|museum)\\b.*")) {
    kategori = "mimari";
} else if (turMetni.matches("(?s).*\\b(mountain|mountains|landscape|panorama|forest|nature)\\b.*")) {
    kategori = "doga";
} else if (turMetni.matches("(?s).*\\b(lake|river|water|island)\\b.*")) {
    kategori = "su";
} else if (turMetni.matches("(?s).*\\b(wildlife|animal|animals|bird|birds)\\b.*")) {
    kategori = "canli";
}

JSONObject item = new JSONObject();
                    item.put("title", page.optString("title", "Wikimedia Commons"));
                    item.put("thumb", thumb);
                        item.put("original", info.optString("url", ""));
                    item.put("source", info.optString("descriptionurl",
                            "https://commons.wikimedia.org/"));
                    item.put("category", kategori);
                    item.put("score", puan);

                    // Sonuçları puana göre azalan sırada tut.
                    int konum = 0;
                    while (konum < secilenler.size()
                            && secilenler.get(konum).optInt("score") >= puan) {
                        konum++;
                    }
                    secilenler.add(konum, item);
                }

                List<JSONObject> cesitliSecilenler = new ArrayList<>();
                java.util.Set<String> kullanilanTurler = new java.util.HashSet<>();

                // Yalnızca en yüksek puanlı iki kesin başlık eşleşmesini göster.
                // Kategori çeşitliliği için alakasız sonuç ekleme.
                for (JSONObject aday : secilenler) {
                    if (cesitliSecilenler.size() >= 2) break;
                    cesitliSecilenler.add(aday);
                }

                secilenler.clear();
                secilenler.addAll(cesitliSecilenler);

                android.util.Log.i("EagleGorsel", "4 - Gösterilecek görsel sayısı: " + secilenler.size());
                if (secilenler.isEmpty()) {
                    gorselDurumunuGoster(kart, "Arama yapıldı ancak görüntülenebilir görsel bulunamadı.");
                    return;
                }

                // Galeri öğelerini mesaj geçmişine kalıcı olarak kaydet.
                try {
                    JSONArray galeriKayitlari = new JSONArray();
                    for (JSONObject item : secilenler) {
                        galeriKayitlari.put(
                                new JSONObject(item.toString())
                        );
                    }
                    mesajaGaleriKaydet(sohbetId, mesajId, galeriKayitlari);
                } catch (Exception kayitHatasi) {
                    android.util.Log.e(
                            "EagleGorsel",
                            "Galeri öğeleri kaydedilemedi.",
                            kayitHatasi
                    );
                }

                if (isFinishing()) return;

                runOnUiThread(() -> {
                    android.util.Log.i("EagleGorsel", "5 - Galeri ekleme aşamasına ulaşıldı");
                    if (isFinishing() || kart.getParent() == null) return;
                    int altSatirIndex = kart.getChildCount() - 1;
                    if (altSatirIndex < 0) return;

                    LinearLayout galeri = new LinearLayout(this);
                    galeri.setOrientation(LinearLayout.VERTICAL);
                    galeri.setPadding(0, 10, 0, 10);

                    for (JSONObject item : secilenler) {
                        String baslik = item.optString("title", "Wikimedia Commons")
                                .replaceFirst("(?i)^File:", "").replace('_', ' ');
                        String thumb = item.optString("thumb", "");
                        String kaynak = item.optString("source", "");

                        TextView baslikView = new TextView(this);
                        baslikView.setText("🖼 " + baslik);
                        baslikView.setTextSize(12);
                        baslikView.setTextColor(Color.GRAY);
                        galeri.addView(baslikView);

                        ImageView resim = new ImageView(this);
                        resim.setAdjustViewBounds(true);
                        resim.setScaleType(ImageView.ScaleType.FIT_CENTER);
                        resim.setContentDescription(baslik);
                        resim.setMaxHeight(420);
                        resim.setLayoutParams(new LinearLayout.LayoutParams(
                                LinearLayout.LayoutParams.MATCH_PARENT,
                                LinearLayout.LayoutParams.WRAP_CONTENT
                        ));
                        resim.setOnClickListener(v -> {
                            try {
                                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(kaynak)));
                            } catch (Exception ignored) {}
                        });
                        galeri.addView(resim);

                        TextView kaynakView = new TextView(this);
                        kaynakView.setText("Kaynak: Wikimedia Commons");
                        kaynakView.setTextSize(11);
                        kaynakView.setTextColor(Color.GRAY);
                        kaynakView.setOnClickListener(v -> {
                            try {
                                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(kaynak)));
                            } catch (Exception ignored) {}
                        });
                        galeri.addView(kaynakView);

                        gorselExecutor.execute(() -> {
                            try {
                                Bitmap bitmap = wikimediaGorselIndir(
                                        thumb, item.optString("original", ""));
                                if (bitmap != null && !isFinishing()) {
                                    runOnUiThread(() -> {
                                        if (resim.getParent() != null) {
                                            resim.setImageBitmap(bitmap);
                                        }
                                    });
                                } else {
                                    android.util.Log.e("EagleGorsel",
                                            "Görsel iki adresle de indirilemedi: " + baslik);
                                    runOnUiThread(() -> {
                                        if (resim.getParent() != null) {
                                            resim.setImageResource(android.R.drawable.ic_menu_report_image);
                                            resim.setContentDescription("Görsel yüklenemedi: " + baslik);
                                        }
                                    });
                                }
                            } catch (Exception hata) {
                                android.util.Log.e("EagleGorsel",
                                        "Görsel indirilemedi: " + thumb, hata);
                                runOnUiThread(() -> {
                                    if (resim.getParent() != null) {
                                        resim.setImageResource(android.R.drawable.ic_menu_report_image);
                                        resim.setContentDescription("Görsel yüklenemedi: " + baslik);
                                    }
                                });
                            }
                        });
                    }

                    kart.addView(galeri, altSatirIndex);
                    kaydirma.post(() -> kaydirma.fullScroll(View.FOCUS_DOWN));
                });

            } catch (Exception e) {
                android.util.Log.e("EagleGorsel", "Commons görsel araması başarısız", e);
                gorselDurumunuGoster(kart, "Görsel araması sırasında bağlantı hatası oluştu: "
                        + (e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage()));
            } finally {
                if (baglanti != null) baglanti.disconnect();
            }
        });
    }



    private void tmdbOneriKartlariEkle(LinearLayout kart, JSONArray oneriler) {
        runOnUiThread(() -> {
            if (isFinishing() || kart == null || kart.getParent() == null) return;

            float yogunluk = getResources().getDisplayMetrics().density;
            int dp = (int) (yogunluk + 0.5f);
            LinearLayout liste = new LinearLayout(this);
            liste.setOrientation(LinearLayout.VERTICAL);
            liste.setPadding(0, 10 * dp, 0, 10 * dp);

            TextView baslik = new TextView(this);
            baslik.setText("🎬 Sana özel yapım önerileri");
            baslik.setTextSize(15);
            baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            baslik.setTextColor(Color.WHITE);
            baslik.setPadding(0, 0, 0, 10 * dp);
            liste.addView(baslik);

            for (int i = 0; i < oneriler.length(); i++) {
                JSONObject item = oneriler.optJSONObject(i);
                if (item == null) continue;

                String afisAdresi = item.optString("poster_url", "");
                if (!afisAdresi.startsWith("https://image.tmdb.org/t/p/")) continue;

                String ad = item.optString("title", "İsimsiz yapım").trim();
                if (ad.isEmpty()) ad = "İsimsiz yapım";

                String tarih = item.optString("release_date", "");
                String yil = tarih.length() >= 4 ? tarih.substring(0, 4) : "";
                String ozet = item.optString("overview", "").trim();
                String kaynakAdresi = item.optString("source_url", "");

                LinearLayout satir = new LinearLayout(this);
                satir.setOrientation(LinearLayout.HORIZONTAL);
                satir.setGravity(Gravity.TOP);
                satir.setPadding(10 * dp, 10 * dp, 10 * dp, 10 * dp);
                satir.setBackground(yuvarlakArkaPlan(
                        Color.rgb(35, 43, 48),
                        Color.rgb(75, 88, 94),
                        12f
                ));

                LinearLayout.LayoutParams satirParams =
                        new LinearLayout.LayoutParams(
                                LinearLayout.LayoutParams.MATCH_PARENT,
                                LinearLayout.LayoutParams.WRAP_CONTENT
                        );
                satirParams.bottomMargin = 10 * dp;
                liste.addView(satir, satirParams);

                ImageView poster = new ImageView(this);
                poster.setScaleType(ImageView.ScaleType.CENTER_CROP);
                poster.setImageResource(android.R.drawable.ic_menu_report_image);
                poster.setContentDescription(ad + " afişi");

                LinearLayout.LayoutParams posterParams =
                        new LinearLayout.LayoutParams(92 * dp, 138 * dp);
                posterParams.rightMargin = 12 * dp;
                satir.addView(poster, posterParams);

                LinearLayout metinler = new LinearLayout(this);
                metinler.setOrientation(LinearLayout.VERTICAL);
                satir.addView(metinler, new LinearLayout.LayoutParams(
                        0,
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        1f
                ));

                TextView adView = new TextView(this);
                adView.setText(ad);
                adView.setTextSize(15);
                adView.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
                adView.setTextColor(Color.WHITE);
                metinler.addView(adView);

                if (!yil.isEmpty()) {
                    TextView yilView = new TextView(this);
                    yilView.setText(yil);
                    yilView.setTextSize(12);
                    yilView.setTextColor(Color.LTGRAY);
                    yilView.setPadding(0, 3 * dp, 0, 5 * dp);
                    metinler.addView(yilView);
                }

                if (!ozet.isEmpty()) {
                    TextView ozetView = new TextView(this);
                    ozetView.setText(ozet);
                    ozetView.setTextSize(12);
                    ozetView.setTextColor(Color.rgb(220, 225, 228));
                    ozetView.setMaxLines(5);
                    ozetView.setEllipsize(android.text.TextUtils.TruncateAt.END);
                    ozetView.setLineSpacing(2 * dp, 1f);
                    metinler.addView(ozetView);
                }

                if (kaynakAdresi.startsWith("https://www.themoviedb.org/")) {
                    satir.setOnClickListener(v -> {
                        try {
                            startActivity(new Intent(
                                    Intent.ACTION_VIEW,
                                    Uri.parse(kaynakAdresi)
                            ));
                        } catch (Exception hata) {
                            Toast.makeText(
                                    this,
                                    "TMDb sayfası açılamadı.",
                                    Toast.LENGTH_SHORT
                            ).show();
                        }
                    });
                }

                final String indirilecekAdres = afisAdresi;
                gorselExecutor.execute(() -> {
                    try {
                        Bitmap bitmap = wikimediaGorselIndir(
                                indirilecekAdres,
                                indirilecekAdres
                        );
                        if (bitmap != null && !isFinishing()) {
                            runOnUiThread(() -> {
                                if (poster.getParent() != null) {
                                    poster.setImageBitmap(bitmap);
                                }
                            });
                        }
                    } catch (Exception hata) {
                        android.util.Log.e(
                                "EagleTMDB",
                                "Öneri afişi yüklenemedi: " + indirilecekAdres,
                                hata
                        );
                    }
                });
            }

            TextView kaynak = new TextView(this);
            kaynak.setText("Yapım ve afiş verileri: TMDb");
            kaynak.setTextSize(11);
            kaynak.setTextColor(Color.GRAY);
            kaynak.setPadding(0, 4 * dp, 0, 4 * dp);
            kaynak.setOnClickListener(v -> {
                try {
                    startActivity(new Intent(
                            Intent.ACTION_VIEW,
                            Uri.parse("https://www.themoviedb.org/")
                    ));
                } catch (Exception ignored) {}
            });
            liste.addView(kaynak);

            TextView atif = new TextView(this);
            atif.setText(
                    "This product uses the TMDB API but is not endorsed or certified by TMDB."
            );
            atif.setTextSize(10);
            atif.setTextColor(Color.GRAY);
            liste.addView(atif);

            int index = Math.max(0, kart.getChildCount() - 1);
            kart.addView(liste, index);
            kaydirma.post(() -> kaydirma.fullScroll(View.FOCUS_DOWN));
        });
    }

    private void tmdbGorselleriEkle(LinearLayout kart, JSONArray gorseller) {
        runOnUiThread(() -> {
            if (isFinishing() || kart == null || kart.getParent() == null) return;

            LinearLayout galeri = new LinearLayout(this);
            galeri.setOrientation(LinearLayout.VERTICAL);
            galeri.setPadding(0, 10, 0, 10);

            TextView baslik = new TextView(this);
            baslik.setText("🖼️ Görseller");
            baslik.setTextSize(14);
            baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            baslik.setTextColor(Color.GRAY);
            galeri.addView(baslik);

            String afisAdresi = "";
            String arkaPlanAdresi = "";
            boolean wikimediaVar = false;
            boolean bingVar = false;
            boolean nasaVar = false;
            boolean tmdbVar = false;

            for (int i = 0; i < gorseller.length(); i++) {
                JSONObject item = gorseller.optJSONObject(i);
                if (item == null) continue;

                String adres = item.optString("url", "");
                String tur = item.optString("type", "image");
                Uri uri = Uri.parse(adres);
                String host = uri.getHost() == null ? "" : uri.getHost().toLowerCase(Locale.ROOT);
                boolean tmdbAdres = "image.tmdb.org".equals(host);
                boolean wikimediaAdres = "upload.wikimedia.org".equals(host)
                        || "thumb.wikimedia.org".equals(host)
                        || "commons.wikimedia.org".equals(host);
                boolean bingAdres = host.endsWith(".mm.bing.net");
                boolean nasaAdres = AstronomyImagePolicy.isPreview(adres);
                if (!"https".equalsIgnoreCase(uri.getScheme())
                        || (!tmdbAdres && !wikimediaAdres && !bingAdres && !nasaAdres)) continue;

                if (tmdbAdres) {
                    if ("poster".equals(tur)) {
                        if (!afisAdresi.isEmpty() || adres.equals(arkaPlanAdresi)) continue;
                        afisAdresi = adres;
                    } else if ("backdrop".equals(tur)) {
                        if (!arkaPlanAdresi.isEmpty() || adres.equals(afisAdresi)) continue;
                        arkaPlanAdresi = adres;
                    } else {
                        continue;
                    }
                    tmdbVar = true;
                } else {
                    if (!"place".equals(tur) && !"image".equals(tur)
                            && !"landmark".equals(tur)) continue;
                    if (wikimediaAdres) wikimediaVar = true;
                    if (bingAdres) bingVar = true;
                    if (nasaAdres) nasaVar = true;
                }

                String ad = item.optString("name", item.optString("title", ""));
                String karakter = item.optString("character", "");
                String etiket;
                if ("poster".equals(tur)) etiket = "Afiş";
                else if ("backdrop".equals(tur)) etiket = "Arka plan";
                else if ("cast".equals(tur)) etiket = "Oyuncu";
                else etiket = "📍";
                if (!ad.isEmpty()) {
                    etiket += ": " + ad;
                    if (!karakter.isEmpty()) etiket += " (" + karakter + ")";
                }

                TextView etiketView = new TextView(this);
                etiketView.setText(etiket);
                etiketView.setTextSize(12);
                etiketView.setTextColor(Color.LTGRAY);
                etiketView.setPadding(0, 10, 0, 4);
                String kaynakUrl = item.optString("source", "");
                if ((kaynakUrl.startsWith("https://") && (wikimediaAdres || bingAdres))
                        || (nasaAdres && AstronomyImagePolicy.sourceMatchesPreview(adres, kaynakUrl))) {
                    etiketView.setOnClickListener(v -> {
                        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(kaynakUrl))); }
                        catch (Exception ignored) {}
                    });
                }
                galeri.addView(etiketView);

                ImageView resim = new ImageView(this);
                resim.setAdjustViewBounds(true);
                resim.setScaleType(ImageView.ScaleType.FIT_CENTER);
                resim.setMaxHeight(520);
                resim.setContentDescription(etiket);
                galeri.addView(resim, new LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                ));

                gorselExecutor.execute(() -> {
                    try {
                        Bitmap bitmap = wikimediaGorselIndir(adres, adres);
                        if (bitmap != null && !isFinishing()) {
                            runOnUiThread(() -> {
                                if (resim.getParent() != null) resim.setImageBitmap(bitmap);
                            });
                        } else {
                            android.util.Log.w("EagleGorsel", "Görsel indirilemedi: " + adres);
                            if (!isFinishing()) runOnUiThread(() ->
                                    etiketView.setText(etiketView.getText() + "  ⚠️ yüklenemedi"));
                        }
                    } catch (Exception hata) {
                        android.util.Log.e("EagleGorsel", "Görsel yüklenemedi: " + adres, hata);
                        if (!isFinishing()) runOnUiThread(() ->
                                etiketView.setText(etiketView.getText() + "  ⚠️ yüklenemedi"));
                    }
                });
            }

            if (wikimediaVar) {
                TextView kaynak = new TextView(this);
                kaynak.setText("Kaynak ve lisans bilgileri: Wikidata / Wikimedia Commons (görsel etiketine dokun)");
                kaynak.setTextSize(11);
                kaynak.setTextColor(Color.GRAY);
                kaynak.setPadding(0, 8, 0, 2);
                galeri.addView(kaynak);
            }
            if (bingVar) {
                TextView kaynak = new TextView(this);
                kaynak.setText("Görsel sonuçları: Bing Görseller (kaynak sayfası için görsel etiketine dokun)");
                kaynak.setTextSize(11);
                kaynak.setTextColor(Color.GRAY);
                kaynak.setPadding(0, 8, 0, 2);
                galeri.addView(kaynak);
            }
            if (nasaVar) {
                TextView kaynak = new TextView(this);
                kaynak.setText("Görsel kaynağı: NASA Image and Video Library (arşiv kaydı için görsel etiketine dokun)");
                kaynak.setTextSize(11);
                kaynak.setTextColor(Color.GRAY);
                kaynak.setPadding(0, 8, 0, 2);
                galeri.addView(kaynak);
            }
            if (tmdbVar) {
                TextView kaynak = new TextView(this);
                kaynak.setText("Görsel ve yapım verileri: TMDb");
                kaynak.setTextSize(11);
                kaynak.setTextColor(Color.GRAY);
                kaynak.setPadding(0, 8, 0, 2);
                kaynak.setOnClickListener(v -> {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://www.themoviedb.org/"))); }
                    catch (Exception ignored) {}
                });
                galeri.addView(kaynak);
                TextView atif = new TextView(this);
                atif.setText("This product uses the TMDB API but is not endorsed or certified by TMDB.");
                atif.setTextSize(10);
                atif.setTextColor(Color.GRAY);
                galeri.addView(atif);
            }

            if (galeri.getChildCount() <= 1) return;
            int index = Math.max(0, kart.getChildCount() - 1);
            kart.addView(galeri, index);
            kaydirma.post(() -> kaydirma.fullScroll(View.FOCUS_DOWN));
        });
    }

    // Hata/sonuç mesajını cevap kartına güvenli biçimde ekle.
    private void gorselDurumunuGoster(LinearLayout kart, String mesaj) {
        runOnUiThread(() -> {
            if (isFinishing() || kart == null || kart.getParent() == null) return;
            TextView durum = new TextView(this);
            durum.setText("🖼 " + mesaj);
            durum.setTextSize(12);
            durum.setTextColor(Color.GRAY);
            durum.setPadding(0, 8, 0, 8);
            int index = Math.max(0, kart.getChildCount() - 1);
            kart.addView(durum, index);
        });
    }

    private void dogrudanWikimediaGorseliEkle(
            LinearLayout kart, String adres,
            String sohbetId, String mesajId) {

        // Doğrudan gelen görseli de mesaj galerisine ekle.
        try {
            JSONObject item = new JSONObject();
            item.put("title", "Orijinal kaynak görseli");
            item.put("thumb", adres);
            item.put("original", adres);
            item.put("source", adres);
            item.put("category", "Wikimedia");

            JSONArray items = new JSONArray();
            items.put(item);

            mesajaGaleriKaydet(sohbetId, mesajId, items);
        } catch (Exception kayitHatasi) {
            android.util.Log.e(
                    "EagleGorsel",
                    "Doğrudan görsel kaydedilemedi.",
                    kayitHatasi
            );
        }

        runOnUiThread(() -> {
            if (isFinishing() || kart == null || kart.getParent() == null) return;

            LinearLayout galeri = new LinearLayout(this);
            galeri.setOrientation(LinearLayout.VERTICAL);
            galeri.setPadding(0, 10, 0, 10);

            TextView baslik = new TextView(this);
            baslik.setText("🖼 Orijinal kaynak görseli");
            baslik.setTextSize(12);
            baslik.setTextColor(Color.GRAY);
            galeri.addView(baslik);

            ImageView resim = new ImageView(this);
            resim.setAdjustViewBounds(true);
            resim.setScaleType(ImageView.ScaleType.FIT_CENTER);
            resim.setMaxHeight(420);
            resim.setContentDescription("Orijinal Wikimedia görseli");
            resim.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            ));
            galeri.addView(resim);

            TextView kaynak = new TextView(this);
            kaynak.setText("Kaynak: Wikimedia");
            kaynak.setTextSize(11);
            kaynak.setTextColor(Color.GRAY);
            kaynak.setOnClickListener(v -> {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(adres)));
                } catch (Exception ignored) {}
            });
            galeri.addView(kaynak);

            int index = Math.max(0, kart.getChildCount() - 1);
            kart.addView(galeri, index);

            gorselExecutor.execute(() -> {
                try {
                    Bitmap bitmap = wikimediaGorselIndir(adres, adres);
                    if (bitmap != null && !isFinishing()) {
                        runOnUiThread(() -> {
                            if (resim.getParent() != null) {
                                resim.setImageBitmap(bitmap);
                            }
                        });
                    } else {
                        runOnUiThread(() -> {
                            if (resim.getParent() != null) {
                                resim.setImageResource(
                                        android.R.drawable.ic_menu_report_image);
                            }
                        });
                    }
                } catch (Exception hata) {
                    android.util.Log.e("EagleGorsel",
                            "Orijinal görsel indirilemedi.", hata);
                    runOnUiThread(() -> {
                        if (resim.getParent() != null) {
                            resim.setImageResource(
                                    android.R.drawable.ic_menu_report_image);
                        }
                    });
                }
            });
        });
    }

    private Bitmap wikimediaGorselIndir(String kucukResimUrl, String orijinalUrl)
            throws IOException {
        String[] adresler = {kucukResimUrl, orijinalUrl};

        for (String adres : adresler) {
            if (adres == null || !adres.startsWith("https://")) continue;

            HttpURLConnection bag = null;
            try {
                bag = (HttpURLConnection) new URL(adres).openConnection();
                // NASA preview URLs have already been scoped to the
                // official image archive; do not follow off-host redirects.
                bag.setInstanceFollowRedirects(!AstronomyImagePolicy.isPreview(adres));
                bag.setConnectTimeout(10000);
                bag.setReadTimeout(15000);
                bag.setRequestProperty("User-Agent",
                        "EagleAI-Android/1.0 (image preview)");

                int kod = bag.getResponseCode();
                String tip = bag.getContentType();

                android.util.Log.i("EagleGorsel",
                        "Görsel HTTP=" + kod + ", tür=" + tip + ", adres=" + adres);

                if (kod != HttpURLConnection.HTTP_OK
                        || tip == null
                        || !tip.toLowerCase(Locale.ROOT).startsWith("image/")) {
                    continue;
                }

                try (InputStream akis = bag.getInputStream()) {
                    Bitmap bitmap = BitmapFactory.decodeStream(akis);
                    if (bitmap != null) return bitmap;
                }
            } catch (Exception hata) {
                android.util.Log.w("EagleGorsel",
                        "Adres başarısız, diğer adres denenecek: " + adres, hata);
            } finally {
                if (bag != null) bag.disconnect();
            }
        }
        return null;
    }

    private GradientDrawable yuvarlakArkaPlan(int renk, int kenarlikRengi, float yaricapDp) {
        float yogunluk = getResources().getDisplayMetrics().density;
        GradientDrawable arkaPlan = new GradientDrawable();
        arkaPlan.setColor(renk);
        arkaPlan.setCornerRadius(yaricapDp * yogunluk);
        arkaPlan.setStroke(Math.max(1, (int) (yogunluk + 0.5f)), kenarlikRengi);
        return arkaPlan;
    }

    private LinearLayout bitcoinFiyatKartiOlustur(String fiyatHam, String guncelleme) {
        float yogunluk = getResources().getDisplayMetrics().density;
        int dp = (int) (16 * yogunluk + 0.5f);

        String fiyatMetni;
        try {
            double fiyat = Double.parseDouble(fiyatHam);
            fiyatMetni = String.format(Locale.US, "$%,.2f", fiyat);
        } catch (Exception hata) {
            fiyatMetni = "$" + fiyatHam;
        }

        LinearLayout kart = new LinearLayout(this);
        kart.setOrientation(LinearLayout.VERTICAL);
        kart.setPadding(dp, dp, dp, dp);
        kart.setBackground(yuvarlakArkaPlan(
                Color.rgb(255, 243, 217),
                Color.rgb(225, 203, 159),
                18
        ));
        kart.setElevation(6f);

        TextView baslik = new TextView(this);
        baslik.setText("BITCOIN  /  BTC");
        baslik.setTextSize(14);
        baslik.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        baslik.setTextColor(Color.rgb(121, 90, 36));
        kart.addView(baslik);

        TextView altBaslik = new TextView(this);
        altBaslik.setText("GÜNCEL FİYAT");
        altBaslik.setTextSize(11);
        altBaslik.setTextColor(Color.rgb(121, 90, 36));
        LinearLayout.LayoutParams altLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        altLp.topMargin = (int) (12 * yogunluk);
        kart.addView(altBaslik, altLp);

        TextView fiyat = new TextView(this);
        fiyat.setText(fiyatMetni);
        fiyat.setTextSize(30);
        fiyat.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        fiyat.setTextColor(Color.rgb(121, 90, 36));
        fiyat.setSingleLine(true);
        fiyat.setTextIsSelectable(true);
        LinearLayout.LayoutParams fiyatLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        fiyatLp.topMargin = (int) (4 * yogunluk);
        kart.addView(fiyat, fiyatLp);

        TextView bilgi = new TextView(this);
        bilgi.setText("Kaynak: CoinGecko\nGüncelleme: " +
                (guncelleme == null || guncelleme.isEmpty()
                        ? "Bilinmiyor" : guncelleme));
        bilgi.setTextSize(11);
        bilgi.setTextColor(Color.rgb(121, 90, 36));
        LinearLayout.LayoutParams bilgiLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        bilgiLp.topMargin = (int) (10 * yogunluk);
        kart.addView(bilgi, bilgiLp);

        TextView kopyala = new TextView(this);
        kopyala.setText("📋  FİYATI KOPYALA");
        kopyala.setTextSize(12);
        kopyala.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        kopyala.setTextColor(Color.rgb(121, 90, 36));
        kopyala.setGravity(Gravity.CENTER);
        kopyala.setPadding(dp, (int) (10 * yogunluk), dp, (int) (10 * yogunluk));
        kopyala.setBackground(yuvarlakArkaPlan(
                Color.rgb(247, 226, 184),
                Color.rgb(225, 203, 159),
                12
        ));
        final String kopyalanacakFiyat = fiyatMetni;
        kopyala.setOnClickListener(v -> {
            ClipboardManager clipboard =
                    (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            ClipData clip = ClipData.newPlainText("Bitcoin fiyatı", kopyalanacakFiyat);
            clipboard.setPrimaryClip(clip);
            Toast.makeText(this, "📋 Bitcoin fiyatı kopyalandı",
                    Toast.LENGTH_SHORT).show();
        });
        LinearLayout.LayoutParams kopyalaLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        kopyalaLp.topMargin = (int) (14 * yogunluk);
        kart.addView(kopyala, kopyalaLp);

        int ekranGenisligi = getResources().getDisplayMetrics().widthPixels;
        int maxGenislik = Math.min(
                (int) (ekranGenisligi * 0.84f),
                (int) (640 * yogunluk)
        );
        LinearLayout.LayoutParams kartLp = new LinearLayout.LayoutParams(
                maxGenislik,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        kartLp.gravity = Gravity.START;
        kartLp.setMargins(0, 0, 0, (int) (12 * yogunluk));
        kart.setLayoutParams(kartLp);

        return kart;
    }


    private LinearLayout sonucKartiOlustur(
            String cevap, JSONArray kodBulgulari, boolean bitcoinFiyati,
            String bitcoinUsd, String bitcoinUpdatedAt, JSONObject finansVerisi,
            String hesaplamaTuru) {
        if (bitcoinFiyati && bitcoinUsd != null && !bitcoinUsd.isEmpty()) {
            return bitcoinFiyatKartiOlustur(bitcoinUsd, bitcoinUpdatedAt);
        }
        if (finansVerisi != null) return finansKartlariOlustur(finansVerisi);
        if ("savings".equalsIgnoreCase(hesaplamaTuru)) {
            LinearLayout kart = birikimSonucKartiOlustur(cevap);
            if (kart != null) return kart;
        }
        return mesajOlustur("🦅\n\n" + cevap, kodBulgulari);
    }

    private String finansEtiketiOku(String metin, String etiket) {
        if (metin == null) return "";
        Matcher m = Pattern.compile("(?im)^\\s*" + Pattern.quote(etiket)
                + "\\s*:\\s*([0-9][0-9., ]*)\\s*(?:TL)?\\s*$").matcher(metin);
        return m.find() ? m.group(1).trim() : "";
    }

    private double turkceParaOku(String deger) {
        if (deger == null || deger.trim().isEmpty()) return Double.NaN;
        try {
            return Double.parseDouble(deger.replace(" ", "").replace(".", "").replace(",", "."));
        } catch (Exception e) { return Double.NaN; }
    }

    private String turkceParaYaz(double tutar) {
        java.text.NumberFormat nf = java.text.NumberFormat.getNumberInstance(new Locale("tr", "TR"));
        nf.setMinimumFractionDigits(2);
        nf.setMaximumFractionDigits(2);
        return nf.format(tutar) + " TL";
    }

    private LinearLayout birikimSonucKartiOlustur(String cevap) {
        String gelirS = finansEtiketiOku(cevap, "Aylık gelir");
        String giderS = finansEtiketiOku(cevap, "Aylık gider");
        String aylikS = finansEtiketiOku(cevap, "Aylık birikim");
        Matcher m = Pattern.compile("(?im)^\\s*(\\d{1,3})\\s+ay\\s+sonunda\\s+birikim\\s*:\\s*([0-9., ]+)\\s*(?:TL)?\\s*$")
                .matcher(cevap == null ? "" : cevap);
        int ay = 0;
        String toplamS = "";
        if (m.find()) {
            try { ay = Integer.parseInt(m.group(1)); } catch (Exception ignored) {}
            toplamS = m.group(2).trim();
        }
        double gelir = turkceParaOku(gelirS);
        double gider = turkceParaOku(giderS);
        double aylik = turkceParaOku(aylikS);
        double toplam = turkceParaOku(toplamS);
        if (Double.isNaN(gelir) || Double.isNaN(gider) || Double.isNaN(aylik)
                || Double.isNaN(toplam) || Double.isInfinite(toplam)) return null;

        int pad = (int)(14 * getResources().getDisplayMetrics().density);
        int yesil = Color.rgb(29, 137, 88);
        int gri = Color.rgb(103, 115, 128);
        LinearLayout kart = new LinearLayout(this);
        kart.setOrientation(LinearLayout.VERTICAL);
        kart.setPadding(pad, pad, pad, pad);
        kart.setBackground(yuvarlakArkaPlan(Color.rgb(255, 243, 217), Color.rgb(225, 203, 159), 18));

        TextView baslik = new TextView(this);
        baslik.setText("🦅 EAGLE-AI  •  FİNANSAL ANALİZ");
        baslik.setTextColor(gri); baslik.setTextSize(12);
        baslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        kart.addView(baslik);

        TextView etiket = new TextView(this);
        etiket.setText("BİRİKİM PLANI HAZIR");
        etiket.setTextColor(yesil); etiket.setTextSize(11);
        etiket.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        etiket.setPadding(0, pad / 2, 0, pad / 2);
        kart.addView(etiket);

        LinearLayout hero = new LinearLayout(this);
        hero.setOrientation(LinearLayout.VERTICAL);
        hero.setPadding(pad, pad, pad, pad);
        hero.setBackground(yuvarlakArkaPlan(Color.rgb(232,247,239), Color.rgb(232,247,239), 14));
        TextView heroBaslik = new TextView(this);
        heroBaslik.setText(ay > 0 ? ay + " AY SONUNDA TAHMİNİ BİRİKİM" : "TOPLAM BİRİKİM");
        heroBaslik.setTextColor(yesil); heroBaslik.setTextSize(12);
        heroBaslik.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        hero.addView(heroBaslik);
        TextView heroTutar = new TextView(this);
        heroTutar.setText(turkceParaYaz(toplam)); heroTutar.setTextColor(Color.rgb(20,105,68));
        heroTutar.setTextSize(26); heroTutar.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        heroTutar.setPadding(0, pad / 3, 0, 0);
        hero.addView(heroTutar);
        kart.addView(hero);

        LinearLayout ikili = new LinearLayout(this);
        ikili.setOrientation(LinearLayout.HORIZONTAL);
        ikili.setPadding(0, pad, 0, 0);
        finansMiniKartEkle(ikili, "AYLIK GELİR", gelir, true);
        finansMiniKartEkle(ikili, "AYLIK GİDER", gider, false);
        kart.addView(ikili);

        TextView aylikSatir = new TextView(this);
        aylikSatir.setText("Aylık birikim   " + turkceParaYaz(aylik));
        aylikSatir.setTextColor(Color.rgb(35,45,58)); aylikSatir.setTextSize(15);
        aylikSatir.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        aylikSatir.setPadding(0, pad, 0, pad / 2);
        kart.addView(aylikSatir);

        double oran = gelir > 0 ? Math.max(0, Math.min(100, aylik / gelir * 100)) : 0;
        TextView oranView = new TextView(this);
        oranView.setText("Gelire göre birikim oranı  •  " + String.format(Locale.getDefault(), "%.1f", oran) + "%");
        oranView.setTextColor(gri); oranView.setTextSize(12);
        kart.addView(oranView);
        android.widget.ProgressBar bar = new android.widget.ProgressBar(this, null,
                android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100); bar.setProgress((int)Math.round(oran));
        bar.setProgressTintList(android.content.res.ColorStateList.valueOf(yesil));
        LinearLayout.LayoutParams barLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, (int)(7 * getResources().getDisplayMetrics().density));
        barLp.topMargin = pad / 2; kart.addView(bar, barLp);

        TextView not = new TextView(this);
        not.setText("Not: Hesaplama sabit aylık birikim varsayımına dayanır; faiz ve yatırım getirisi dahil değildir.");
        not.setTextColor(gri); not.setTextSize(11); not.setPadding(0, pad, 0, 0);
        kart.addView(not);
        return kart;
    }

    private void finansMiniKartEkle(LinearLayout parent, String baslik, double tutar, boolean gelir) {
        int gap = (int)(6 * getResources().getDisplayMetrics().density);
        LinearLayout mini = new LinearLayout(this);
        mini.setOrientation(LinearLayout.VERTICAL);
        mini.setPadding(gap + 4, gap + 4, gap + 4, gap + 4);
        mini.setBackground(yuvarlakArkaPlan(Color.rgb(246,248,250), Color.rgb(235,239,243), 12));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        lp.setMargins(0, 0, gap, 0); parent.addView(mini, lp);
        TextView b = new TextView(this); b.setText(baslik); b.setTextColor(Color.rgb(105,116,130));
        b.setTextSize(10); b.setTypeface(Typeface.DEFAULT, Typeface.BOLD); mini.addView(b);
        TextView t = new TextView(this); t.setText(turkceParaYaz(tutar));
        t.setTextColor(gelir ? Color.rgb(31,142,93) : Color.rgb(190,75,70));
        t.setTextSize(14); t.setTypeface(Typeface.DEFAULT, Typeface.BOLD); mini.addView(t);
    }

    private LinearLayout finansKartlariOlustur(JSONObject veri) {
        LinearLayout liste = new LinearLayout(this);
        liste.setOrientation(LinearLayout.VERTICAL);

        JSONArray ogeler = veri.optJSONArray("items");
        if (ogeler == null) return liste;

        float yogunluk = getResources().getDisplayMetrics().density;
        int ekranGenisligi = getResources().getDisplayMetrics().widthPixels;
        int maxGenislik = Math.min(
                (int) (ekranGenisligi * 0.84f),
                (int) (640 * yogunluk)
        );
        boolean altin = "gold".equalsIgnoreCase(veri.optString("type"));

        for (int i = 0; i < ogeler.length(); i++) {
            JSONObject oge = ogeler.optJSONObject(i);
            if (oge == null) continue;

            String kod = altin
                    ? oge.optString("name", "ALTIN")
                    : oge.optString("code", "");

            String fiyatMetni;
            if (altin) {
                String alis = oge.optString("buy", "");
                String satis = oge.optString("sell", "");
                if (alis.isEmpty() || satis.isEmpty()) continue;
                fiyatMetni = "ALIŞ   " + alis + " TL\nSATIŞ  " + satis + " TL";
            } else {
                String deger = oge.optString("value", "");
                if (deger.isEmpty()) continue;
                fiyatMetni = deger + " TL";
            }

            int arkaRenk;
            int kenarlik;
            int vurgu;

            arkaRenk = Color.rgb(255, 243, 217);
            kenarlik = Color.rgb(225, 203, 159);
            vurgu = Color.rgb(121, 90, 36);

            int dp = (int) (16 * yogunluk + 0.5f);
            LinearLayout kart = new LinearLayout(this);
            kart.setOrientation(LinearLayout.VERTICAL);
            kart.setPadding(dp, dp, dp, dp);
            kart.setBackground(yuvarlakArkaPlan(arkaRenk, kenarlik, 18));
            kart.setElevation(6f);

            TextView baslik = new TextView(this);
            baslik.setText(altin ? "🟡 " + kod : kod + "  /  TÜRK LİRASI");
            baslik.setTextSize(14);
            baslik.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
            baslik.setTextColor(vurgu);
            kart.addView(baslik);

            TextView fiyat = new TextView(this);
            fiyat.setText(fiyatMetni);
            fiyat.setTextSize(altin ? 19 : 29);
            fiyat.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
            fiyat.setTextColor(Color.rgb(121, 90, 36));
            fiyat.setTextIsSelectable(true);

            LinearLayout.LayoutParams fiyatLp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            fiyatLp.topMargin = (int) (12 * yogunluk);
            kart.addView(fiyat, fiyatLp);

            TextView kopyala = new TextView(this);
            kopyala.setText("📋  FİYATLARI KOPYALA");
            kopyala.setTextSize(12);
            kopyala.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
            kopyala.setTextColor(Color.rgb(121, 90, 36));
            kopyala.setGravity(Gravity.CENTER);
            kopyala.setPadding(dp, (int) (10 * yogunluk), dp, (int) (10 * yogunluk));
            kopyala.setBackground(yuvarlakArkaPlan(
                    Color.rgb(247, 226, 184), kenarlik, 12
            ));

            final String kopyalanacak = kod + "\n" + fiyatMetni;
            kopyala.setOnClickListener(v -> {
                ClipboardManager clipboard =
                        (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                if (clipboard != null) {
                    clipboard.setPrimaryClip(
                            ClipData.newPlainText("Finans fiyatı", kopyalanacak)
                    );
                    Toast.makeText(this, "Fiyatlar kopyalandı", Toast.LENGTH_SHORT).show();
                }
            });

            LinearLayout.LayoutParams kopyalaLp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            kopyalaLp.topMargin = (int) (12 * yogunluk);
            kart.addView(kopyala, kopyalaLp);

            LinearLayout.LayoutParams kartLp = new LinearLayout.LayoutParams(
                    maxGenislik,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            kartLp.gravity = Gravity.START;
            kartLp.bottomMargin = (int) (12 * yogunluk);
            liste.addView(kart, kartLp);
        }

        return liste;
    }

    private LinearLayout mesajOlustur(String metin) {
        return mesajOlustur(metin, null);
    }

    private LinearLayout mesajOlustur(String metin, JSONArray bulgular) {
        return mesajOlustur(metin, bulgular, false);
    }

    private int[] pastelMesajRenkleri(String metin, boolean arastirma) {
        if (arastirma) return new int[]{0xFFE8F2FC, 0xFFBED2E6, 0xFF244B70};
        String baslik = metin.replaceFirst("^🦅\\s*", "").trim().split("\\n", 2)[0]
                .toLowerCase(new Locale("tr", "TR"));
        if (baslik.contains("eagle hava") || baslik.startsWith("🌤"))
            return new int[]{0xFFE4F4F7, 0xFFBCDCE2, 0xFF245E70};
        if (baslik.contains("eagle spor") || baslik.startsWith("🏆") || baslik.startsWith("⚽"))
            return new int[]{0xFFE7F4E8, 0xFFBBD8C0, 0xFF285C39};
        if (baslik.contains("eagle haber") || baslik.startsWith("📰") || baslik.startsWith("gündem"))
            return new int[]{0xFFFCEBDD, 0xFFE8C9B4, 0xFF854B32};
        if (baslik.startsWith("❌") || baslik.startsWith("⚠") || baslik.startsWith("api geçersiz"))
            return new int[]{0xFFFCE7E7, 0xFFE5B8B8, 0xFF983E3E};
        if (baslik.contains("hesaplama sonucu") || baslik.contains("işlem sonucu") || baslik.matches("[+-]?\\d[\\d.,]*"))
            return new int[]{0xFFEFE8FA, 0xFFCFBEE6, 0xFF604484};
        if (baslik.contains("eagle finans") || baslik.startsWith("💰") || baslik.startsWith("💱"))
            return new int[]{0xFFFFF3D9, 0xFFE1CB9F, 0xFF795A24};
        return new int[]{0xFFF5F2EC, 0xFFDED6C9, 0xFF514B42};
    }

    private LinearLayout mesajOlustur(String metin, JSONArray bulgular, boolean arastirma) {
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(16, 14, 16, 14);

        if (metin.startsWith("Sen: ")) {
            kutu.setBackgroundResource(R.drawable.kullanici_mesaji_cercevesi);
        } else {
            kutu.setBackgroundResource(R.drawable.eagle_mesaji_cercevesi);
        }
        kutu.setElevation(6f);

        boolean kullaniciMesaji = metin.startsWith("Sen: ");
        int[] pastel = pastelMesajRenkleri(metin, arastirma);
        if (!kullaniciMesaji) kutu.setBackground(yuvarlakArkaPlan(pastel[0], pastel[1], 14));

        LinearLayout kimlikSatiri = new LinearLayout(this);
        kimlikSatiri.setOrientation(LinearLayout.HORIZONTAL);
        kimlikSatiri.setGravity(Gravity.CENTER_VERTICAL);
        kimlikSatiri.setPadding(0, 0, 0, 8);

        TextView avatar = new TextView(this);
        avatar.setText(kullaniciMesaji ? "👤" : "🦅");
        avatar.setTextSize(17);
        avatar.setGravity(Gravity.CENTER);
        avatar.setBackground(yuvarlakArkaPlan(
                kullaniciMesaji
                        ? Color.rgb(231, 218, 194)
                        : Color.rgb(196, 232, 234),
                kullaniciMesaji
                        ? Color.rgb(199, 169, 121)
                        : Color.rgb(85, 174, 181),
                18
        ));
        kimlikSatiri.addView(avatar, new LinearLayout.LayoutParams(34, 34));

        TextView kimlik = new TextView(this);
        kimlik.setText(kullaniciMesaji ? "SEN" : "EAGLE-AI");
        kimlik.setTextSize(11);
        kimlik.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        kimlik.setTextColor(kullaniciMesaji
                ? Color.rgb(145, 105, 45)
                : pastel[2]);

        LinearLayout.LayoutParams kimlikLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        kimlikLp.setMargins(9, 0, 0, 0);
        kimlikSatiri.addView(kimlik, kimlikLp);

        kutu.addView(kimlikSatiri);
        // Kart başlığındaki kimlik bilgileri mesaj gövdesinde tekrar etmesin.
        String gorunenMetin = metin;
        if (kullaniciMesaji && gorunenMetin.startsWith("Sen: ")) {
            gorunenMetin = gorunenMetin.substring(5).trim();
        } else if (gorunenMetin.startsWith("🦅")) {
            gorunenMetin = gorunenMetin.replaceFirst("^🦅\\s*", "").trim();
        }
        if (arastirma
                && (gorunenMetin.contains("SÜPER LİG PUAN DURUMU")
                || gorunenMetin.contains("TAKIM|"))) {
            icerikleriGuvenliEkle(kutu, gorunenMetin, bulgular);
        } else if (arastirma) {
            uzunMetinOlustur(kutu, gorunenMetin);
        } else {
            icerikleriGuvenliEkle(kutu, gorunenMetin, bulgular);
        }

        LinearLayout altSatir = new LinearLayout(this);
        altSatir.setOrientation(LinearLayout.HORIZONTAL);
        altSatir.setGravity(Gravity.CENTER_VERTICAL);

        TextView saat = new TextView(this);
        saat.setText(
                new SimpleDateFormat("HH:mm", java.util.Locale.getDefault())
                        .format(new Date())
        );
        saat.setTextSize(11);
        saat.setTextColor(Color.rgb(119, 132, 145));
        LinearLayout.LayoutParams saatLp = new LinearLayout.LayoutParams(
                0,
                LinearLayout.LayoutParams.WRAP_CONTENT,
                1f
        );
        saat.setLayoutParams(saatLp);

        TextView kopyalaBtn = new TextView(this);
        kopyalaBtn.setText("📋");
        kopyalaBtn.setTextSize(18);
        kopyalaBtn.setGravity(Gravity.CENTER);
        kopyalaBtn.setPadding(12, 4, 4, 4);
        kopyalaBtn.setContentDescription("Mesajı kopyala");
        kopyalaBtn.setOnClickListener(v -> {
            ClipboardManager clipboard =
                    (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            String kopyalanacak = metin;
            if (kopyalanacak.startsWith("Sen: ")) {
                kopyalanacak = kopyalanacak.substring(5).trim();
            } else if (kopyalanacak.startsWith("🦅")) {
                kopyalanacak = kopyalanacak.replaceFirst("^🦅\\s*", "").trim();
            }
            ClipData clip = ClipData.newPlainText("Eagle Mesaj", kopyalanacak);
            clipboard.setPrimaryClip(clip);
            Toast.makeText(this, "📋 Mesaj kopyalandı", Toast.LENGTH_SHORT).show();
        });

        altSatir.addView(saat);
        altSatir.addView(kopyalaBtn);
        kutu.addView(altSatir);

        int ekranGenisligi = getResources().getDisplayMetrics().widthPixels;
        int maxBalonGenisligi = (int) (ekranGenisligi * 0.84f);
        int ekranSiniri = (int) (640 * getResources().getDisplayMetrics().density);
        maxBalonGenisligi = Math.min(maxBalonGenisligi, ekranSiniri);

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                maxBalonGenisligi,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        lp.gravity = metin.startsWith("Sen: ")
                ? Gravity.END : Gravity.START;

        lp.setMargins(0, 0, 0, 12);
        kutu.setLayoutParams(lp);

        return kutu;
    }

    private void uzunCevapOlustur(LinearLayout kutu, String metin) {
        final int limit = 500;

        int kes = metin.lastIndexOf(" ", limit);

        if (kes < 300) {
            kes = limit;
        }

        final String kisaMetin = metin.substring(0, kes).trim();
        final String tamMetin = metin;

        LinearLayout alan = new LinearLayout(this);
        alan.setOrientation(LinearLayout.VERTICAL);

        TextView metinTv = normalMetinOlustur(kisaMetin);

        TextView devamBtn = new TextView(this);
        devamBtn.setText("Daha fazlasını göster");
        devamBtn.setTextSize(14);
        devamBtn.setTypeface(
                Typeface.create("sans-serif-medium", Typeface.NORMAL)
        );
        devamBtn.setTextColor(Color.rgb(39, 103, 120));
        devamBtn.setGravity(Gravity.CENTER);
        devamBtn.setPadding(18, 12, 18, 12);

        GradientDrawable kenarlik = new GradientDrawable();
        kenarlik.setColor(Color.TRANSPARENT);
        kenarlik.setStroke(2, Color.rgb(177, 205, 211));
        kenarlik.setCornerRadius(24);
        devamBtn.setBackground(kenarlik);

        LinearLayout.LayoutParams btnLp =
                new LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.WRAP_CONTENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                );

        btnLp.gravity = Gravity.CENTER_HORIZONTAL;
        btnLp.setMargins(0, 12, 0, 4);
        devamBtn.setLayoutParams(btnLp);

        devamBtn.setOnClickListener(v -> {
            boolean acik =
                    "Daha azını göster".contentEquals(devamBtn.getText());

            alan.removeAllViews();

            if (!acik) {
                // Açıldığında mevcut kod blokları da normal şekilde çizilecek.
                mesajIcerigiEkle(alan, tamMetin);
                alan.addView(devamBtn);
                devamBtn.setText("Daha azını göster");
            } else {
                // Tekrar kısa önizlemeye dön.
                alan.addView(normalMetinOlustur(kisaMetin));
                alan.addView(devamBtn);
                devamBtn.setText("Daha fazlasını göster");
            }
        });

        alan.addView(metinTv);
        alan.addView(devamBtn);
        kutu.addView(alan);
    }

    private void sesiMetneCevir() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    3001
            );
            return;
        }

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
        );
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
        intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Konuş...");

        try {
            startActivityForResult(intent, 2001);
        } catch (Exception e) {
            Toast.makeText(
                    this,
                    "Ses tanıma bu cihazda desteklenmiyor",
                    Toast.LENGTH_SHORT
            ).show();
        }
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode,
            String[] permissions,
            int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);

        if (requestCode == 3001
                && grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            sesiMetneCevir();
        }
    }

    private void sesSecimMenusuGoster() {
        if (konusmaMotoru == null) {
            Toast.makeText(this, "Ses motoru hazır değil", Toast.LENGTH_SHORT).show();
            return;
        }

        java.util.List<Voice> turkceSesler = new java.util.ArrayList<>();
        java.util.List<String> gosterimListesi = new java.util.ArrayList<>();

        try {
            Set<Voice> sesler = konusmaMotoru.getVoices();
            if (sesler != null) {
                for (Voice v : sesler) {
                    if (v.getLocale().getLanguage().equals("tr")) {
                        turkceSesler.add(v);
                        gosterimListesi.add(v.getName());
                    }
                }
            }
        } catch (Exception e) {
            Toast.makeText(this, "Sesler alınamadı", Toast.LENGTH_SHORT).show();
            return;
        }

        if (turkceSesler.isEmpty()) {
            Toast.makeText(this, "Türkçe ses bulunamadı", Toast.LENGTH_SHORT).show();
            return;
        }

        String[] isimler = gosterimListesi.toArray(new String[0]);

        new AlertDialog.Builder(this)
                .setTitle("Bir ses seç (dinlemek için dokun)")
                .setItems(isimler, (dialog, which) -> {
                    Voice secilen = turkceSesler.get(which);
                    konusmaMotoru.setVoice(secilen);

                    SharedPreferences sp = getSharedPreferences("eagle_ses", MODE_PRIVATE);
                    sp.edit().putString("secili_ses", secilen.getName()).apply();

                    konusmaMotoru.speak(
                            "Merhaba, ben Eagle Yapay Zeka. Bu benim sesim.",
                            TextToSpeech.QUEUE_FLUSH,
                            null,
                            "ses_testi"
                    );
                })
                .setNegativeButton("Kapat", null)
                .show();
    }

    private void sesMotoruBaslat() {
        konusmaMotoru = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                konusmaMotoru.setLanguage(new Locale("tr", "TR"));
                konusmaMotoru.setPitch(1.05f);
                konusmaMotoru.setSpeechRate(1.0f);

                try {
                    Set<Voice> sesler = konusmaMotoru.getVoices();
                    if (sesler != null) {
                        Voice enIyi = null;
                        for (Voice v : sesler) {
                            if (v.getLocale().getLanguage().equals("tr")
                                    && v.getName().toLowerCase().contains("female")) {
                                enIyi = v;
                                break;
                            }
                        }
                        if (enIyi == null) {
                            for (Voice v : sesler) {
                                if (v.getLocale().getLanguage().equals("tr")) {
                                    enIyi = v;
                                    break;
                                }
                            }
                        }
                        SharedPreferences sp = getSharedPreferences("eagle_ses", MODE_PRIVATE);
                        String kayitliSes = sp.getString("secili_ses", null);

                        if (kayitliSes != null) {
                            for (Voice v : sesler) {
                                if (v.getName().equals(kayitliSes)) {
                                    enIyi = v;
                                    break;
                                }
                            }
                        }

                        if (enIyi != null) {
                            konusmaMotoru.setVoice(enIyi);
                        }
                    }
                } catch (Exception e) {
                    // Ses listesi alinamazsa varsayilan sesle devam.
                }
            }
        });
    }

    private void metniSesliOku(String metin) {
        if (konusmaMotoru == null || !sesAcik) {
            return;
        }

        // Süper Lig tablosunda yalnızca takım adları ve puanları seslendirilir.
        if (metin != null && metin.contains("EAGLE SPOR")
                && metin.contains("SÜPER LİG PUAN DURUMU")) {
            StringBuilder takimPuanlari = new StringBuilder();

            for (String satir : metin.split("\\n")) {
                String temizSatir = satir.trim();
                if (!temizSatir.startsWith("TAKIM|")) continue;

                String[] alanlar = temizSatir.split("\\|", -1);
                if (alanlar.length >= 11
                        && !alanlar[2].trim().isEmpty()
                        && alanlar[10].trim().matches("\\d+")) {
                    if (takimPuanlari.length() > 0) {
                        takimPuanlari.append(". ");
                    }
                    takimPuanlari.append(alanlar[2].trim())
                            .append(" ")
                            .append(alanlar[10].trim())
                            .append(" puan");
                }
            }

            if (takimPuanlari.length() > 0) {
                konusmaMotoru.speak(
                        takimPuanlari.toString(),
                        TextToSpeech.QUEUE_FLUSH,
                        null,
                        "eagle_cevap"
                );
            }
            return;
        }

        String temizMetin = metin.replaceAll("```[a-zA-Z]*\\n[\\s\\S]*?```", " ");
        temizMetin = temizMetin.replaceAll("(?im)^\\s*Kaynaklar:\\s*\\n[\\s\\S]*$", " ");
        temizMetin = temizMetin.replaceAll("(?im)^\\s*(?:Kaynak|Görsel|Lisans)\\s*:\\s*[^\\r\\n]*", " ");
        temizMetin = temizMetin.replaceAll("\\[([^\\]\\r\\n]+)\\]\\(https?://[^)\\s]+\\)", "$1");
        temizMetin = temizMetin.replaceAll("(?i)(?:https?://|www\\.)[^\\s<>]+", " ");
        temizMetin = temizMetin.replaceAll("\\[\\d+(?:\\s*,\\s*\\d+)*\\]", " ");
        temizMetin = temizMetin.replaceAll("[\\*#_>`]", "");

        // Emoji ve emoji sembollerini TTS'den çıkar.
        temizMetin = temizMetin.replaceAll(
                "[\\x{1F000}-\\x{1FAFF}\\x{2600}-\\x{27BF}\\x{2300}-\\x{23FF}\\x{2B00}-\\x{2BFF}\\x{FE0F}\\x{200D}]",
                " "
        );

        temizMetin = temizMetin.replaceAll("\\s{2,}", " ").trim();

        if (temizMetin.isEmpty()) {
            return;
        }

        // Skorları TTS için doğal okut: 2-0 / 2–0 -> 2 0
        // Görünen cevapta 2-0 aynen korunur.
        String sesMetni = temizMetin.replaceAll(
                "(.+?)\\s+(\\d{1,3})\\s*[-–]\\s*(\\d{1,3})\\s+(.+)",
                "$1 $2 $4 $3"
        );

        konusmaMotoru.speak(
                sesMetni,
                TextToSpeech.QUEUE_FLUSH,
                null,
                "eagle_cevap"
        );
    }

    private void dosyaSec() {
        String[] secenekler = {"📷 Kamera", "🖼️ Galeri", "📁 Dosyalar"};

        new AlertDialog.Builder(this)
                .setTitle("Ekle")
                .setItems(secenekler, (dialog, which) -> {
                    if (which == 0) {
                        kameraAc();
                    } else if (which == 1) {
                        galeriAc();
                    } else {
                        dosyalardanSec();
                    }
                })
                .show();
    }

    private String guvenliProjeAdi(String ad) {
        if (ad == null || ad.trim().isEmpty()) {
            return "eagle_project";
        }
        String temiz = ad.trim().replaceAll("[^A-Za-z0-9._-]", "_");
        if (temiz.isEmpty() || temiz.equals(".") || temiz.equals("..")) {
            return "eagle_project";
        }
        return temiz;
    }

    private void projeZipIndirmeButonuEkle(
            LinearLayout kart, JSONObject dosyalar, String projeAdi) {

        Button kaydetBtn = new Button(this);
        kaydetBtn.setText("📦 Projeyi ZIP olarak kaydet");
        kaydetBtn.setAllCaps(false);
        kaydetBtn.setTextColor(Color.rgb(42, 58, 72));
        kaydetBtn.setBackground(yuvarlakArkaPlan(
                Color.rgb(226, 234, 239),
                Color.rgb(194, 211, 221),
                14
        ));

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        lp.setMargins(12, 8, 12, 12);
        kart.addView(kaydetBtn, lp);

        kaydetBtn.setOnClickListener(v -> {
            bekleyenProjeDosyalari = dosyalar;
            bekleyenProjeAdi = guvenliProjeAdi(projeAdi);

            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("application/zip");
            intent.putExtra(
                    Intent.EXTRA_TITLE,
                    bekleyenProjeAdi + ".zip"
            );

            try {
                startActivityForResult(intent, PROJE_ZIP_KAYDET);
            } catch (Exception e) {
                bekleyenProjeDosyalari = null;
                Toast.makeText(
                        this,
                        "Dosya kaydetme ekranı açılamadı",
                        Toast.LENGTH_LONG
                ).show();
            }
        });
    }

    private void projeZipDosyasiniKaydet(Uri hedef) {
        if (hedef == null || bekleyenProjeDosyalari == null) {
            Toast.makeText(this, "Kaydedilecek proje bulunamadı",
                    Toast.LENGTH_SHORT).show();
            return;
        }

        try {
            OutputStream raw = getContentResolver().openOutputStream(hedef);
            if (raw == null) {
                throw new IOException("Dosya akışı açılamadı");
            }

            int eklenen = 0;
            try (java.util.zip.ZipOutputStream zip =
                         new java.util.zip.ZipOutputStream(raw)) {

                java.util.Iterator<String> keys =
                        bekleyenProjeDosyalari.keys();

                while (keys.hasNext()) {
                    String yol = keys.next();

                    if (yol == null || yol.trim().isEmpty()
                            || yol.startsWith("/")
                            || yol.contains("\\")
                            || yol.matches("(^|/)\\.\\.(/|$)")
                            || yol.matches("^[A-Za-z]:.*")) {
                        continue;
                    }

                    Object deger = bekleyenProjeDosyalari.opt(yol);
                    if (!(deger instanceof String)) {
                        continue;
                    }

                    String icerik = (String) deger;
                    String zipYolu = guvenliProjeAdi(bekleyenProjeAdi)
                            + "/" + yol;

                    zip.putNextEntry(new java.util.zip.ZipEntry(zipYolu));
                    zip.write(icerik.getBytes(StandardCharsets.UTF_8));
                    zip.closeEntry();
                    eklenen++;
                }

                zip.finish();
            }

            if (eklenen == 0) {
                throw new IOException("ZIP içine yazılabilir dosya bulunamadı");
            }

            Toast.makeText(
                    this,
                    "📦 " + eklenen + " dosya ZIP olarak kaydedildi",
                    Toast.LENGTH_LONG
            ).show();

        } catch (Exception e) {
            android.util.Log.e(
                    "EAGLE_PROJECT",
                    "ZIP kaydedilemedi: " + e.getMessage(),
                    e
            );
            Toast.makeText(
                    this,
                    "ZIP kaydedilemedi: " + e.getMessage(),
                    Toast.LENGTH_LONG
            ).show();
        } finally {
            bekleyenProjeDosyalari = null;
        }
    }

    private void galeriAc() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("image/*");
        startActivityForResult(intent, 1001);
    }

    private void dosyalardanSec() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("*/*");
        startActivityForResult(intent, 1001);
    }

    private void kameraAc() {
        Intent intent = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE);
        if (intent.resolveActivity(getPackageManager()) != null) {
            startActivityForResult(intent, 1002);
        } else {
            Toast.makeText(this, "Kamera bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);

        if (requestCode == PROJE_ZIP_KAYDET) {
            if (resultCode == RESULT_OK && data != null) {
                projeZipDosyasiniKaydet(data.getData());
            } else {
                bekleyenProjeDosyalari = null;
            }
            return;
        }

        if (requestCode == 1002) {
            if (resultCode == RESULT_OK && data != null && data.getExtras() != null) {
                android.graphics.Bitmap foto =
                        (android.graphics.Bitmap) data.getExtras().get("data");

                if (foto != null) {
                    try {
                        File cacheDosya = new File(
                                getCacheDir(),
                                "eagle_kamera_" + System.currentTimeMillis() + ".jpg"
                        );

                        FileOutputStream cikis = new FileOutputStream(cacheDosya);
                        foto.compress(
                                android.graphics.Bitmap.CompressFormat.JPEG,
                                90,
                                cikis
                        );
                        cikis.flush();
                        cikis.close();

                        secilenDosyaUri = FileProvider.getUriForFile(
                                this,
                                "com.eagleai.borclar.fileprovider",
                                cacheDosya
                        );

                        onizlemeResmi.setImageBitmap(foto);
                        onizlemeAlani.setVisibility(View.VISIBLE);

                        Toast.makeText(
                                this,
                                "📷 Fotoğraf eklendi",
                                Toast.LENGTH_SHORT
                        ).show();

                    } catch (Exception exc) {
                        android.util.Log.e(
                                "EAGLE_CAMERA",
                                "Fotoğraf kaydedilemedi: " + exc.getMessage()
                        );
                        Toast.makeText(
                                this,
                                "Fotoğraf kaydedilemedi",
                                Toast.LENGTH_SHORT
                        ).show();
                    }
                }
            }
            return;
        }

        if (requestCode == 2001) {
            if (resultCode == RESULT_OK && data != null) {
                java.util.ArrayList<String> sonuclar = data.getStringArrayListExtra(
                        RecognizerIntent.EXTRA_RESULTS
                );
                if (sonuclar != null && !sonuclar.isEmpty()) {
                    String metin = sonuclar.get(0);
            android.util.Log.d("EAGLE_MIC", "Mikrofon sonucu: " + metin);
                    String mevcut = mesajKutusu.getText().toString();
                    if (mevcut.isEmpty()) {
                        mesajKutusu.setText(metin);
                    } else {
                        mesajKutusu.setText(mevcut + " " + metin);
                    }
                    mesajKutusu.setSelection(mesajKutusu.getText().length());

                    // 🎤 Konuşma metni hazırsa otomatik gönder.
                    mesajGonder();
                }
            }
            return;
        }

        if (requestCode != 1001 || resultCode != RESULT_OK || data == null) {
            return;
        }

        secilenDosyaUri = data.getData();
        Uri uri = secilenDosyaUri;

        if (uri == null) {
            Toast.makeText(this, "Dosya seçilemedi", Toast.LENGTH_SHORT).show();
            return;
        }

        try {
            String dosyaAdi = uri.getLastPathSegment();
            String mime = getContentResolver().getType(uri);

            if (mime == null) {
                mime = "application/octet-stream";
            }

            if (mime.startsWith("image/")) {
                onizlemeResmi.setImageURI(uri);
                onizlemeAlani.setVisibility(View.VISIBLE);
            }

            /*
             * Metin dosyalarını oku.
             * Resim, APK, ZIP, TAR.GZ gibi binary dosyaları
             * UTF-8 olarak okumuyoruz.
             */
            boolean metinDosyasi =
                    mime.startsWith("text/") ||
                    mime.equals("application/json") ||
                    mime.equals("application/xml") ||
                    mime.equals("application/javascript") ||
                    mime.equals("application/x-python") ||
                    mime.equals("application/x-java");

            if (metinDosyasi) {

                InputStream inputStream =
                        getContentResolver().openInputStream(uri);

                if (inputStream == null) {
                    Toast.makeText(
                            this,
                            "Dosya okunamadı",
                            Toast.LENGTH_SHORT
                    ).show();
                    return;
                }

                BufferedReader reader =
                        new BufferedReader(
                                new InputStreamReader(
                                        inputStream,
                                        StandardCharsets.UTF_8
                                )
                        );

                StringBuilder icerik = new StringBuilder();
                String satir;

                while ((satir = reader.readLine()) != null) {
                    icerik.append(satir).append("\n");
                }

                reader.close();

                mesajKutusu.setText(
                        "📎 Dosya: " + dosyaAdi + "\n\n" +
                        icerik.toString()
                );

                mesajKutusu.setSelection(mesajKutusu.length());

                Toast.makeText(
                        this,
                        "📄 Metin dosyası eklendi",
                        Toast.LENGTH_SHORT
                ).show();

            } else {

                // 📷 Resmi sohbet alanında önizle
                if (mime.startsWith("image/")) {

                    ImageView onizleme = new ImageView(this);
                    onizleme.setImageURI(uri);
                    onizleme.setAdjustViewBounds(true);
                    onizleme.setScaleType(
                            ImageView.ScaleType.CENTER_CROP
                    );

                    LinearLayout.LayoutParams resimLp =
                            new LinearLayout.LayoutParams(
                                    LinearLayout.LayoutParams.MATCH_PARENT,
                                    420
                            );

                    resimLp.setMargins(18, 10, 18, 10);


                    kaydirma.post(() ->
                            kaydirma.fullScroll(
                                    View.FOCUS_DOWN
                            )
                    );

                    mesajKutusu.setText("");

                    Toast.makeText(
                            this,
                            "📷 Resim hazır — mesajını yazıp GÖNDER'e bas.",
                            Toast.LENGTH_SHORT
                    ).show();

                } else {

                    mesajKutusu.setText(
                            "📎 " + dosyaAdi + "\n" +
                            "Tür: " + mime + "\n\n" +
                            "Dosya Eagle-AI'ye gönderilmeye hazır."
                    );

                    mesajKutusu.setSelection(
                            mesajKutusu.length()
                    );

                    Toast.makeText(
                            this,
                            "📎 Dosya hazır",
                            Toast.LENGTH_SHORT
                    ).show();
                }
            }

        } catch (Exception e) {
            Toast.makeText(
                    this,
                    "Dosya işlenemedi: " + e.getMessage(),
                    Toast.LENGTH_LONG
            ).show();
        }
    }

    @Override
    protected void onDestroy() {

        if (konusmaMotoru != null) {
            konusmaMotoru.stop();
            konusmaMotoru.shutdown();
        }

        executor.shutdownNow();
        // shutdown(): sıradaki galeri kaydı yarıda kesilmez, bitirilir.
        gorselExecutor.shutdown();

        super.onDestroy();
    }

    private void scrollMesajAlaniAlta() {
        try {
            if (kaydirma != null) {
                kaydirma.post(() ->
                        kaydirma.fullScroll(android.view.View.FOCUS_DOWN)
                );
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
    }
}

