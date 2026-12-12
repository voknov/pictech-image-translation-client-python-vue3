-- PicTech 图片编辑器 2.0.8 · 客户自存模板参考表（MySQL 8.0 / InnoDB）
-- 在客户选定的业务库中执行。已有同名表时，本脚本不会修改表结构或数据。
-- 应用层先校验账号权限，子账号缺省或去除空白后为空时，写入已授权的主账号 ID。
CREATE TABLE IF NOT EXISTS editor_annotation_template (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT
        COMMENT '模板主键，自增正整数。接口以十进制字符串返回 id，用于读取详情和删除',
    main_account_id VARCHAR(100) COLLATE utf8mb4_bin NOT NULL
        COMMENT '所属主账号 ID，取自服务端已认证的账号。区分大小写，最长 100 个字符，不存密钥',
    sub_account_id VARCHAR(100) COLLATE utf8mb4_bin NOT NULL
        COMMENT '所属子账号 ID，每次请求独立确定。省略或为空时使用主账号 ID，不存 NULL 或空字符串',
    kind VARCHAR(16) NOT NULL
        COMMENT '模板类型，由服务端按路由确定。watermark 表示水印，dimension 预留给标尺',
    name VARCHAR(60) NOT NULL
        COMMENT '模板显示名称，去除首尾空白后 1 至 60 个字符。同一主账号、子账号和类型下区分大小写且唯一',
    settings MEDIUMTEXT NOT NULL
        COMMENT '一层水印的 settings 对象序列化为 JSON，含文字或 PNG 标志、颜色、不透明度、大小、旋转、布局和可选的相对位置',
    updated_at BIGINT UNSIGNED NOT NULL
        COMMENT '服务端保存时生成的 Unix 毫秒时间戳，映射为接口数字 updatedAt，用于按最新保存时间排序',
    PRIMARY KEY (id),
    UNIQUE KEY uk_account_kind_name (main_account_id, sub_account_id, kind, name),
    KEY idx_account_kind_updated (main_account_id, sub_account_id, kind, updated_at, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
  COMMENT='图片编辑器模板，按主账号、子账号及类型隔离，2.0.8 仅水印面板使用模板';
