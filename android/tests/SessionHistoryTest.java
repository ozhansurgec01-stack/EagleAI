package com.eagleai.borclar;

public final class SessionHistoryTest {
    private static void check(boolean condition) {
        if (!condition) throw new AssertionError();
    }
    public static void main(String[] args) {
        SessionHistory h = new SessionHistory();
        long initial = h.epoch();
        for (int i = 0; i < 15; i++) h.record(initial, "question " + i, "answer " + i);
        check(h.snapshot(initial).size() == 10);
        check(h.snapshot(initial).get(0).question.equals("question 5"));
        h.snapshot(initial).clear();
        check(h.snapshot(initial).size() == 10);
        h.record(initial, "failed new topic", "Bağlantı hatası");
        check(h.snapshot(initial).get(9).question.equals("failed new topic"));
        h.clear();
        long next = h.epoch();
        h.record(initial, "late previous answer", "old");
        check(h.snapshot(next).isEmpty());
        h.record(next, "current topic", "new");
        check(h.snapshot(initial).isEmpty());
        check(h.snapshot(next).size() == 1);
    }
}
