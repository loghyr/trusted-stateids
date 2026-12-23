# Trusted-stateids draft

Follow the instructions inherited from the parent IETF directory.
Use the IETF draft skill and the configured IETF review prompts.
Follow STYLE.md, which points to the shared flexfiles-v2 style guide.

This draft is a standalone control protocol with an RFC 8435
binding. Keep normative dependencies limited to published RFCs.
Future layout specifications own their operation-specific bindings.
Preserve operation numbers 89, 90, and 91 unless the author requests
a change. Record substantive split decisions in SPLIT-NOTES.md.

Build with `make`, check source with `make check-source`, and compile
XDR with `make check-xdr BASE_NFS4_XDR=/path/to/rfc7863.txt`.
