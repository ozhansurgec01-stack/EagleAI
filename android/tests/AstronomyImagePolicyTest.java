package com.eagleai.borclar;

public class AstronomyImagePolicyTest {
    private static int tests = 0;
    private static void check(boolean value) {
        tests++;
        if (!value) throw new AssertionError("Case " + tests);
    }
    public static void main(String[] args) {
        String p = "https://images-assets.nasa.gov/image/PIA_fixture/PIA_fixture~thumb.jpg";
        String s = "https://images.nasa.gov/details/PIA_fixture";
        check(AstronomyImagePolicy.isPreview(p));
        check(AstronomyImagePolicy.isSource(s));
        check(AstronomyImagePolicy.sourceMatchesPreview(p,s));
        check(!AstronomyImagePolicy.sourceMatchesPreview(p,"https://images.nasa.gov/details/OTHER"));
        check(!AstronomyImagePolicy.isPreview(p.replace("https:", "http:")));
        check(!AstronomyImagePolicy.isPreview(p.replace("nasa.gov", "nasa.gov.evil.test")));
        check(!AstronomyImagePolicy.isPreview(p.replace("nasa.gov", "nasa.gov:444")));
        check(!AstronomyImagePolicy.isPreview(p+"?redirect=x"));
        check(!AstronomyImagePolicy.isPreview(p.replace("~thumb.jpg","~thumb.svg")));
        check(!AstronomyImagePolicy.isPreview(p.replace("PIA_fixture~","OTHER~")));
        check(!AstronomyImagePolicy.isSource("https://images.nasa.gov.evil.test/details/PIA_fixture"));
        check(!AstronomyImagePolicy.isSource("https://images.nasa.gov/details/PIA_fixture?x=1"));
        System.out.println("AstronomyImagePolicy: " + tests + "/" + tests + " passed");
    }
}
