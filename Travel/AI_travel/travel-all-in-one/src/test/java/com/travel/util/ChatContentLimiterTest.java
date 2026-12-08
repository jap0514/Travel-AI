package com.travel.util;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class ChatContentLimiterTest {

    @Test
    void keepsContentWithinLimit() {
        assertEquals("hello", ChatContentLimiter.truncate("hello", 5));
    }

    @Test
    void truncatesContentAboveLimit() {
        assertEquals("hel", ChatContentLimiter.truncate("hello", 3));
    }

    @Test
    void convertsNullToEmptyString() {
        assertEquals("", ChatContentLimiter.truncate(null, 10));
    }

    @Test
    void rejectsInvalidLimit() {
        assertThrows(
                IllegalArgumentException.class,
                () -> ChatContentLimiter.truncate("hello", 0)
        );
    }
}
