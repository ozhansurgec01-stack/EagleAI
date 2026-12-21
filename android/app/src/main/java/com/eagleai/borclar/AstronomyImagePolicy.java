package com.eagleai.borclar;

import java.net.URI;
import java.util.regex.Pattern;

/** Only explicitly identified NASA archive previews and source pages. */
final class AstronomyImagePolicy {
    private static final Pattern ID =
            Pattern.compile("[A-Za-z0-9][A-Za-z0-9_. -]{0,99}");
    private static final Pattern FILE =
            Pattern.compile("~(?:thumb|small)\\.(?:jpg|jpeg|png)", Pattern.CASE_INSENSITIVE);

    static boolean isPreview(String url) {
        try {
            URI u = new URI(url);
            if (!"https".equalsIgnoreCase(u.getScheme())
                    || !"images-assets.nasa.gov".equalsIgnoreCase(u.getHost())
                    || u.getRawUserInfo() != null || u.getPort() != -1
                    || u.getRawQuery() != null || u.getRawFragment() != null) return false;
            String[] parts = u.getPath().split("/", -1);
            if (parts.length != 4 || !"image".equals(parts[1])
                    || !ID.matcher(parts[2]).matches() || !parts[3].startsWith(parts[2])) return false;
            return FILE.matcher(parts[3].substring(parts[2].length())).matches();
        } catch (Exception ignored) {
            return false;
        }
    }

    static boolean isSource(String url) {
        try {
            URI u = new URI(url);
            if (!"https".equalsIgnoreCase(u.getScheme())
                    || !"images.nasa.gov".equalsIgnoreCase(u.getHost())
                    || u.getRawUserInfo() != null || u.getPort() != -1
                    || u.getRawQuery() != null || u.getRawFragment() != null) return false;
            String[] parts = u.getPath().split("/", -1);
            return parts.length == 3 && "details".equals(parts[1]) && ID.matcher(parts[2]).matches();
        } catch (Exception ignored) {
            return false;
        }
    }
    static boolean sourceMatchesPreview(String preview, String source) {
        if (!isPreview(preview) || !isSource(source)) return false;
        try {
            return new URI(preview).getPath().split("/", -1)[2]
                    .equals(new URI(source).getPath().split("/", -1)[2]);
        } catch (Exception ignored) {
            return false;
        }
    }
}
