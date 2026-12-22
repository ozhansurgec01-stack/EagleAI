package com.eagleai.borclar;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;

/** Opt-in local voice/chat history; no cloud backup and no global chat mix. */
final class EvaHistoryStore {
    private final SharedPreferences prefs;
    EvaHistoryStore(Context context) {
        prefs=context.getApplicationContext().getSharedPreferences("eagle_eva_history_v1",Context.MODE_PRIVATE);
    }
    boolean enabled() { return prefs.getBoolean("enabled",false); }
    void restore(SessionHistory history) {
        if (!enabled()) return;
        try {
            JSONArray rows=new JSONArray(prefs.getString("turns","[]"));
            for(int i=Math.max(0,rows.length()-SessionHistory.LIMIT);i<rows.length();i++) {
                JSONObject row=rows.getJSONObject(i);
                Object q=row.opt("question"),a=row.opt("answer");
                if (!(q instanceof String)||!(a instanceof String)) {history.clear();return;}
                history.record(history.epoch(),(String)q,(String)a);
            }
        } catch(Exception ignored) {history.clear();}
    }
    private boolean save(SessionHistory history, boolean enable) {
        if (!enable && !enabled()) return true;
        try {
            JSONArray rows=new JSONArray();
            for(SessionHistory.Turn turn:history.snapshot(history.epoch())) {
                // Oversize questions become a context barrier, never a
                // truncated prompt that could resolve to a different topic.
                String q=turn.question.length()<=240?turn.question:"";
                String a=q.isEmpty()?"":turn.answer.substring(0,Math.min(12000,turn.answer.length()));
                rows.put(new JSONObject().put("question",q).put("answer",a));
            }
            return prefs.edit().putBoolean("enabled",true).putString("turns",rows.toString()).commit();
        } catch(Exception e) {return false;}
    }
    void persist(SessionHistory history) { save(history,false); }
    String command(String message,SessionHistory history) {
        String q=ProfileMemory.norm(message).replaceFirst("[?.!]+$","");
        switch(q) {
            case "eva gecmisini sakla":
                return save(history,true) ? "Tamam, EVA konuşmasının son 10 soru-cevabını bu cihazda saklayacağım." : "EVA geçmişini kaydedemedim.";
            case "eva gecmisini saklama":
                history.clear();
                return prefs.edit().clear().commit() ? "EVA'nın kayıtlı geçmişini sildim ve saklamayı kapattım." : "EVA geçmişini silemedim.";
            case "eva gecmisini temizle":
                history.clear();
                return prefs.edit().remove("turns").commit() ? "EVA konuşma geçmişini temizledim." : "EVA geçmişini silemedim.";
            default: return null;
        }
    }
}
