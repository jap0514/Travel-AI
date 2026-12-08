package com.travel.util;

/**
 * Applies a deterministic safety limit before persisting chat content.
 */
public final class ChatContentLimiter {

    private ChatContentLimiter() {
    }

    public static String truncate(String content, int maxLength) {
        if (maxLength <= 0) {
            throw new IllegalArgumentException("maxLength must be positive");
        }
        String safeContent = content == null ? "" : content;
        return safeContent.length() <= maxLength
                ? safeContent
                : safeContent.substring(0, maxLength);
    }
}
