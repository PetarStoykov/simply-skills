---
type: llm
focus: trace
weight: 1
---

The findings flag that end = page * size + 1 in shop/pagination.py returns one item too many per page (pages overlap by one item)
