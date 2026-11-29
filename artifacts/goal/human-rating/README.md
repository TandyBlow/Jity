# Narration blind review (T43)

A self-contained review sheet for human ratings of 12 harbor narration samples
from three sources: 4B teacher (t), assistant-written (m), self-generated (s).
The source labels are not shown on the page; `mapping.json` holds them.

## How to use

1. Open `narration-review.html` in a browser (double-click; no server needed).
2. Expand the facts for each sample, rate 忠实 (facts/no invention) and 自然
   (reads like fiction) from 1 to 5; comments optional.
3. Click 复制结果 and paste the JSON back into the conversation.

Ratings are drafts in the browser's localStorage; nothing is uploaded. The
artifact publisher is unavailable in this session (claude.ai login required),
so the page is delivered as a local file.

## Files

| file | purpose |
| --- | --- |
| `narration-review.html` | The review sheet (12 samples, two scales). |
| `mapping.json` | Sample id -> hidden source tag. |

## Limits

Six points per source family would be better than four; this is a first pass to
judge whether the copy-heavy samples are acceptable and whether the assistant
writes more naturally than the 4B teacher.
