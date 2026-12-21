# R15.5f pre-analysis (R15.5e A_clean marks re-read)

All values ms relative to `store_post` (D_commit origin) unless noted.

| case | D_commit | D_DOM | render_end | label_layout | canvas_layout | commit | vm | t_ui | paint | commit→vm | vm→ui | ui→paint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c01 | 148.8 | 190.4 | 4.7 | 127.9 | 148.7 | 148.8 | 155.8 | 339.2 | 498.4 | 7.0 | 183.4 | 159.2 |
| c03 | 125.7 | 169.2 | 4.1 | 121.6 | 125.6 | 125.7 | 132.1 | 294.9 | 748.1 | 6.4 | 162.8 | 453.2 |
| c04 | 124.2 | 162.1 | 4.9 | 119.5 | 124.1 | 124.2 | 129.6 | 286.3 | 672.1 | 5.4 | 156.7 | 385.8 |
| c05 | 203.7 | 239.5 | 8.6 | 196.1 | 203.7 | 203.7 | 213.8 | 443.2 | 819.8 | 10.1 | 229.4 | 376.6 |
| c07 | 142.3 | 137.7 | 6.8 | 125.2 | 142.3 | 142.3 | 147.1 | 280.0 | 404.7 | 4.8 | 132.9 | 124.7 |
| c09 | 109.2 | 130.1 | 6.0 | 105.3 | 109.1 | 109.2 | 113.7 | 239.3 | 569.6 | 4.5 | 125.6 | 330.3 |

## long-task alignment (renderer timeOrigin)

- **c01** rel_commit=181226.7 rel_ui=181417.1
  - LT start=181076 dur=340 end=181416 contains_commit=True ends_at_ui=True
- **c03** rel_commit=326743.0 rel_ui=326912.2
  - LT start=326616 dur=296 end=326912 contains_commit=True ends_at_ui=True
- **c04** rel_commit=401362.3 rel_ui=401524.4
  - LT start=401237 dur=287 end=401524 contains_commit=True ends_at_ui=True
- **c05** rel_commit=469882.5 rel_ui=470122.0
  - LT start=469678 dur=444 end=470122 contains_commit=True ends_at_ui=True
- **c07** rel_commit=105462.6 rel_ui=105600.3
  - LT start=105319 dur=281 end=105600 contains_commit=True ends_at_ui=True
- **c09** rel_commit=254267.7 rel_ui=254397.8
  - LT start=254157 dur=241 end=254398 contains_commit=True ends_at_ui=True
