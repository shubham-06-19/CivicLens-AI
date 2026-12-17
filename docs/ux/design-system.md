# Design system

Proposed tokens for the shared shell. Check actual contrast in browser before acceptance.

| Token | Value | Use |
| --- | --- | --- |
| Ink | #142D42 | Headings and navigation |
| Teal | #006D68 | Primary actions and active links |
| Canvas | #F4F7F8 | Page background |
| Surface | #FFFFFF | Panels and forms |
| Muted ink | #465C6D | Supporting text |
| Border | #CBD7DC | Dividers and input outlines |
| Warning | #835000 | Caution text on pale amber |
| Error | #A52B35 | Errors and destructive actions |

Use system sans fonts. Page title 28–32 px, section 20–24 px, body 16 px, supporting text 14 px. Use 4, 8, 12, 16, 24 and 32 px spacing. Limit shadows to overlays. Use one primary action per task, outlined secondary actions and underlined text links. Inputs have visible labels, hints and inline errors.

Use consistent line icons with text labels. Map controls stay clear of attribution and legends. Legends pair color with labels and patterns where possible. Use a sequential scale for magnitude and a diverging scale for change around zero. Show units, dates, missing values and source in charts; provide a data table alternative. Do not use color alone for status.

Use four status labels with descriptive text: Reviewed, Exploratory, Suggested for review, Not enough data. Failed and loading states describe the next action. Target WCAG 2.2 AA, 4.5:1 text contrast, 3:1 non-text controls, 44 px touch targets, visible focus, logical tab order and reduced motion. Announce progress with a polite live region and errors with an alert. Dialogs trap and restore focus and close with Escape.
