# Lumen Notes sync engine v2

Lumen Notes is a note-taking app for small research teams that work offline. This spec describes the second version of the sync engine, which replaces the nightly merge job with live conflict-free merging.

Our internal benchmark shows sync latency dropped 40% year over year after the rewrite. Most of the gain came from batching small writes.

Lumen is the fastest sync engine on the market. Engineers generally agree that CRDTs are the only sane choice for offline editing.

Sync conflicts occur in roughly 3 percent of sessions, according to the July usage report [2]. Most of these conflicts resolve without user action.

Phase 1 ships in the first quarter and covers personal notebooks. Phase 2 adds shared folders and permission checks. The security review for the offline cache is still pending.

Open question: should deleted notes stay in the offline cache for seven days or until the next full sync?
