package com.eagleai.borclar;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class ArchiveContextTest {
    static void check(boolean c) { if (!c) throw new AssertionError(); }
    static SessionHistory.ArchiveRow row(String text) {return SessionHistory.archiveRow(text,false);}
    public static void main(String[] args) {
        SessionHistory h=new SessionHistory();
        long old=h.epoch();
        h.record(old,"old chat","old response");
        List<SessionHistory.ArchiveRow> a=new ArrayList<>();
        for(int i=0;i<15;i++){a.add(row("Sen: question "+i));a.add(row("🦅\n\nanswer "+i));}
        h.restoreArchive(a);
        long current=h.epoch();
        check(h.snapshot(current).size()==10);
        check(h.snapshot(current).get(0).question.equals("question 5"));
        h.record(old,"late reply","old response");
        check(h.snapshot(current).size()==10);
        h.restoreArchive(Arrays.asList(row("Sen: Other topic"),row("🦅\n\nOther answer")));
        check(h.snapshot(h.epoch()).size()==1);
        check(h.snapshot(h.epoch()).get(0).question.equals("Other topic"));
        h.restoreArchive(Arrays.asList(row("Sen: topic"),row("🦅\n\nanswer"),row("Sen: unfinished")));
        check(h.snapshot(h.epoch()).isEmpty());
        h.restoreArchive(Arrays.asList(row("Sen: older"),row("🦅\n\nanswer"),
                SessionHistory.archiveRow("Sen: photo",true),row("🦅\n\nphoto answer"),
                row("Sen: new topic"),row("🦅\n\nnew answer")));
        check(h.snapshot(h.epoch()).size()==1);
        check(h.snapshot(h.epoch()).get(0).question.equals("new topic"));
    }
}
