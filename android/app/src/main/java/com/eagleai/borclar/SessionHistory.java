package com.eagleai.borclar;

import java.util.ArrayList;
import java.util.List;

/** Ten completed turns, isolated to the active in-memory conversation. */
final class SessionHistory {
    static final int LIMIT = 10;
    static final class Turn {
        final String question, answer;
        Turn(String question, String answer) {
            this.question = question;
            this.answer = answer;
        }
    }
    static final class ArchiveRow {
        final String role, text;
        ArchiveRow(String role, String text) { this.role=role;this.text=text; }
    }
    static ArchiveRow archiveRow(String display, boolean blocked) {
        if (display == null || blocked) return new ArchiveRow("boundary","");
        if (display.startsWith("Sen: ")) return new ArchiveRow("user",display.substring(5));
        if (display.startsWith("🦅\n\n")) return new ArchiveRow("model",display.substring("🦅\n\n".length()));
        return new ArchiveRow("boundary","");
    }
    private final ArrayList<Turn> turns = new ArrayList<>();
    private long epoch = 0;

    synchronized long epoch() { return epoch; }
    synchronized void clear() {
        turns.clear();
        epoch++;
    }
    synchronized List<Turn> snapshot(long expected) {
        return expected == epoch ? new ArrayList<>(turns) : new ArrayList<>();
    }
    /** Reattach only complete, contiguous turns in the selected archive.
     * A malformed, attachment or unfinished row stops older-topic recall. */
    synchronized void restoreArchive(List<ArchiveRow> rows) {
        clear();
        ArrayList<Turn> selected=new ArrayList<>();
        for (int i=rows.size()-1;i>=1 && selected.size()<LIMIT;i-=2) {
            ArchiveRow a=rows.get(i),u=rows.get(i-1);
            if (!"model".equals(a.role)||!"user".equals(u.role)||u.text.trim().isEmpty()) break;
            selected.add(0,new Turn(u.text,a.text));
        }
        turns.addAll(selected);
    }
    synchronized void record(long expected, String question, String answer) {
        if (expected != epoch) return; // late response from a different chat
        turns.add(new Turn(question == null ? "" : question, answer == null ? "" : answer));
        while (turns.size() > LIMIT) turns.remove(0);
    }
}
