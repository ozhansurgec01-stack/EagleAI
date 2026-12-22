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
    synchronized void record(long expected, String question, String answer) {
        if (expected != epoch) return; // late response from a different chat
        turns.add(new Turn(question == null ? "" : question, answer == null ? "" : answer));
        while (turns.size() > LIMIT) turns.remove(0);
    }
}
