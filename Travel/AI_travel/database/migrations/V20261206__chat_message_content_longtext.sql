-- Widen chat content to support long AI planning responses.
-- Application-level protection is configured by CHAT_CONTENT_MAX_LENGTH.
ALTER TABLE chat_message
    MODIFY COLUMN content LONGTEXT NOT NULL COMMENT '内容';
