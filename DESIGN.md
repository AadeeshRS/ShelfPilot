# ShelfPilot interface

The two clients share a light work surface with a graphite store header or
rail, compact work-sheet rows and visibly different states for incomplete
coverage, failure and completed work. Associates use the app under store
lighting. Managers review a wide evidence image beside its findings.

| Role | Color |
| --- | --- |
| Canvas | `#f3f2ee` |
| Surface | `#fcfcf9` |
| Dividers | `#d5d5cf` |
| Text | `#252a2e` |
| Navigation | `#272c32` |
| Selection | `#e3e8ed` |
| Primary action and evidence labels | `#2b4862` |
| Browser focus | `#305879` |
| Uncertainty | Amber with a label and recovery text |
| Completion | Green with a status label |

Web uses a system sans-serif stack and a narrow graphite rail that becomes top
navigation on phones. The active view stays highlighted. A single summary strip
uses persisted store-day counts above Recent scans. Underlined shelf codes open
evidence. The wide photo sits beside a findings column that leads with slot and
facing counts, or the reason and recovery guidance for an inconclusive scan.
“Coverage complete” describes photo coverage. The discrepancy count stays
visible alongside it. Returning from evidence keeps the current scan filter and
page and focuses the scan that opened it. A private-photo error keeps findings
and detections visible. Task assignment shows saving, confirmation and conflict
feedback next to the assignee field. Initial web placeholders are static. The
short content transition follows the browser’s reduced-motion setting.

Android uses a graphite store header and a labeled Scan, History and Tasks bar
with a selected destination. Open camera is the filled action, and Choose
fixture JPEG is a secondary text action. Compact back and refresh controls
retain 48 dp touch targets. Review keeps preparation, measured transfer,
verification and retry directly below the photo. The task row groups shelf code, product, facings and
state and gives the available task transition the filled action. Text follows
Android font scaling and rows wrap when needed. A server-confirmed task
completion reveals a short checkmark and updates the durable status label.
Android’s Remove animations setting displays the mark immediately.

The evidence photo uses the stored oriented aspect ratio on both clients. The photo
caption groups provenance and the box control. Numbered detection boxes
correspond to a text list that remains available when boxes are hidden.

Photo provenance is the canonical project-owned fixture manifest or an
explicitly captured demo photo. The interface labels fixture-derived output.
One shared geometry utility positions boxes in normalized photo coordinates.
