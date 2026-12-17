# Accessibility audit

The existing browser check covers all eleven routes at 1440, 768 and 390 pixels,
including visible form labels, horizontal overflow, drawing controls and Escape
focus return. The interface provides visible focus styles, reduced motion
styles, labeled controls, keyboard annotation and coordinate entry for maps.
AI citations use links and loading states use status announcements.

These checks cover selected WCAG 2.2 AA criteria. Screen reader testing, full
contrast measurement, zoom testing and complete dialog and table review remain
outstanding. Coordinate canvases lack street context. An approved basemap can
be added later without changing the fallback. No public tile service is used.

## CL-D05-027B

Run the existing browser script with AXE_PATH pointing to a trusted local axe-core 4.10.3 axe.min.js. The authenticated analyst session covered eleven routes at 1440, 768 and 390 pixels. All 33 scans returned zero violations for WCAG 2 A/AA and 2.1 A/AA tags including applicable contrast and accessible-name rules. The check now fails on unlabeled fields and serious or critical violations. Drawing controls, mobile navigation Escape and focus restoration passed. No verified blocking UI defect was observed in these states.

The run did not exercise every dialog, validation message, review interaction, keyboard path, live announcement or screen reader. Coordinate entry remains the map alternative. AI citation and report authorization were checked through the API. This is partial coverage, without a formal compliance claim.
