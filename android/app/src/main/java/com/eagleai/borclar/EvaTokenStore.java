package com.eagleai.borclar;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

public final class EvaTokenStore {

    private static final String ALIAS = "eva_voice_key";

    private static SecretKey key() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);

        if (!ks.containsAlias(ALIAS)) {
            KeyGenerator kg = KeyGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_AES,
                "AndroidKeyStore");

            kg.init(new KeyGenParameterSpec.Builder(
                ALIAS,
                KeyProperties.PURPOSE_ENCRYPT |
                KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(
                    KeyProperties.ENCRYPTION_PADDING_NONE)
                .build());

            kg.generateKey();
        }

        return (SecretKey) ks.getKey(ALIAS, null);
    }

    public static void save(Context c, String token)
        throws Exception {

        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, key());

        byte[] data = cipher.doFinal(token.getBytes("UTF-8"));

        c.getSharedPreferences("eva_secure", 0)
            .edit()
            .putString("iv", Base64.encodeToString(
                cipher.getIV(), Base64.NO_WRAP))
            .putString("data", Base64.encodeToString(
                data, Base64.NO_WRAP))
            .apply();
    }

    public static String load(Context c) {
        try {
            android.content.SharedPreferences p =
                c.getSharedPreferences("eva_secure", 0);

            String iv = p.getString("iv", "");
            String data = p.getString("data", "");

            if (iv.isEmpty() || data.isEmpty()) return "";

            Cipher cipher = Cipher.getInstance(
                "AES/GCM/NoPadding");

            cipher.init(Cipher.DECRYPT_MODE, key(),
                new GCMParameterSpec(128,
                    Base64.decode(iv, Base64.NO_WRAP)));

            return new String(cipher.doFinal(
                Base64.decode(data, Base64.NO_WRAP)), "UTF-8");

        } catch (Exception e) {
            return "";
        }
    }
}
