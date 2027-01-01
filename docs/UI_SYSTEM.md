# Workspace design

## Sprint 4

The signed-in /dashboard route is now the builder. A 238 px project rail and a 780 px composer surround the conversation. Project and view query parameters reopen designs. The original /workspace/[projectId] path remains available. Light tokens load before hydration. Light, Dark and System are persisted locally. Chat and editor drafts use separate per-user session keys. Enter sends and Shift+Enter inserts a line. The resize separator supports pointer and arrow keys on wide screens. See [browser captures](sprint4/EVIDENCE.md).


The original / redirected to /auth or /dashboard. The old sidebar sent all seven links to the dashboard. The new / shows a sample and links to authentication. /auth restores sessions. /dashboard owns project creation, example opt-in, search and management. /workspace/[projectId] owns the connected design, experiments and existing project tools.

See sprint3/before for the original screens. A single graphite shell, blue actions, readable neutral secondary text and visible keyboard focus replace duplicate navigation. Geometry and schematic drawings use scalable SVG for a CPU fallback. The central view stays usable when docks collapse. Mobile inspectors open as sheets. Explicit save separates edits from evidence. Experiments retains the standalone engineering history.
