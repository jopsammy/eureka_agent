# 跨语言语料对照结果（Rust unicode-width 0.2.3 vs JS EurekaUnicodeWidthProvider）

- total_cases: 40 | mismatches: 0

| id | category | Rust grapheme widths | JS grapheme widths | Rust total | JS total | match |
|---|---|---|---|---|---|---|
| ascii_a | ascii | [1] | [1] | 1 | 1 | YES |
| ascii_word | ascii | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1] | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1] | 14 | 14 | YES |
| ascii_digits | ascii | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1] | [1, 1, 1, 1, 1, 1, 1, 1, 1, 1] | 10 | 10 | YES |
| ascii_space | ascii | [1] | [1] | 1 | 1 | YES |
| cjk_zhong | cjk | [2] | [2] | 2 | 2 | YES |
| cjk_word | cjk | [2, 2, 2, 2] | [2, 2, 2, 2] | 8 | 8 | YES |
| mixed_ascii_cjk | cjk | [1, 2, 1, 2, 1] | [1, 2, 1, 2, 1] | 7 | 7 | YES |
| emoji_grinning | emoji | [2] | [2] | 2 | 2 | YES |
| emoji_rocket | emoji | [2] | [2] | 2 | 2 | YES |
| emoji_two | emoji | [2, 2] | [2, 2] | 4 | 4 | YES |
| emoji_text_warning | emoji | [1] | [1] | 1 | 1 | YES |
| emoji_vs16_warning | vs16 | [2] | [2] | 2 | 2 | YES |
| emoji_vs16_heart | vs16 | [2] | [2] | 2 | 2 | YES |
| emoji_vs16_sun | vs16 | [2] | [2] | 2 | 2 | YES |
| emoji_vs16_copyright | vs16 | [2] | [2] | 2 | 2 | YES |
| emoji_vs15_sun | vs15 | [1] | [1] | 1 | 1 | YES |
| emoji_vs15_heart | vs15 | [1] | [1] | 1 | 1 | YES |
| emoji_vs15_shrink_watch | vs15 | [1] | [1] | 1 | 1 | YES |
| emoji_vs15_default_grin | vs15 | [2] | [2] | 2 | 2 | YES |
| emoji_zwj_family | zwj | [2] | [2] | 2 | 2 | YES |
| emoji_zwj_heart_fire | zwj | [2] | [2] | 2 | 2 | YES |
| emoji_zwj_grin | zwj | [2] | [2] | 2 | 2 | YES |
| emoji_zwj_woman_tech | zwj | [2] | [2] | 2 | 2 | YES |
| emoji_skin_thumbs | skin_tone | [2] | [2] | 2 | 2 | YES |
| emoji_skin_zwj_tech | skin_tone | [2] | [2] | 2 | 2 | YES |
| emoji_skin_alone | skin_tone | [2] | [2] | 2 | 2 | YES |
| flag_ri_single | flags | [1] | [1] | 1 | 1 | YES |
| flag_ri_pair_cn | flags | [2] | [2] | 2 | 2 | YES |
| flag_ri_pairs | flags | [2, 2] | [2, 2] | 4 | 4 | YES |
| keycap_1 | keycap | [2] | [2] | 2 | 2 | YES |
| keycap_hash | keycap | [2] | [2] | 2 | 2 | YES |
| keycap_star | keycap | [2] | [2] | 2 | 2 | YES |
| keycap_no_vs16 | keycap | [1] | [1] | 1 | 1 | YES |
| combining_e_acute | combining | [1] | [1] | 1 | 1 | YES |
| combining_e_multi | combining | [1] | [1] | 1 | 1 | YES |
| combining_cjk | combining | [2] | [2] | 2 | 2 | YES |
| combining_emoji | combining | [2] | [2] | 2 | 2 | YES |
| emoji_tag_england | tag | [2] | [2] | 2 | 2 | YES |
| mixed_sentence | mixed | [2, 2, 1, 2, 1, 2, 2, 1, 2] | [2, 2, 1, 2, 1, 2, 2, 1, 2] | 15 | 15 | YES |
| mixed_all | mixed | [1, 2, 2, 2, 2, 1, 1, 2] | [1, 2, 2, 2, 2, 1, 1, 2] | 13 | 13 | YES |
