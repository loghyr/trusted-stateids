# pNFS Trusted Stateid Control Protocol

Working source for the individual Internet-Draft
`draft-haynes-nfsv4-trusted-stateids`.

The draft defines TRUST_STATEID, REVOKE_STATEID, and
BULK_REVOKE_STATEID, with a proposed binding to the Flexible File
layout in RFC 8435. It has no normative dependency on Flex Files v2.
The operation numbers remain 89, 90, and 91. NFSv4.2 EXCHANGE_ID
feature negotiation selects the updated contract on the metadata,
data, and control paths. EXCHGID4_FLAG_USE_PNFS_CONTROL selects a
separate control-purpose clientid; its request cannot also request
the metadata-server or non-pNFS server role. Authentication and
issuer authorization remain required.
NFS4ERR_TRUST_REQUIRED (10112) supports restoration through
LAYOUTERROR reporting and bounded client backoff.
Each trusted stateid authorizes one identity. Multiple identities
can hold concurrent trusted grants for a file while sharing the
client's layout-control state. Cross-user authorization reuse is
prohibited.

Source: [loghyr/trusted-stateids](https://github.com/loghyr/trusted-stateids).
The GitHub repository hosts the working source and CI artifacts.
No Datatracker submission or hosted editor's copy is configured.

## Build

The Makefile uses Martin Thomson's
[i-d-template](https://github.com/martinthomson/i-d-template).
On the first build it obtains the template in the ignored `lib/`
directory. The template installs its Python and Ruby dependencies
locally. Git, GNU make, Python 3.10 or later, Ruby with Bundler, and
the dependencies listed in the template's
[setup instructions](https://github.com/martinthomson/i-d-template/blob/main/doc/SETUP.md)
are required. PDF output also requires Enscript and Ghostscript.

```sh
make                 # paginated text and HTML, plus template lint
make pdf             # PDF from the paginated text
make check-source    # source, references, and split-boundary checks
make xdr             # extract the extension declarations
make idnits          # check the rendered Internet-Draft
```

To compile the extension against the published NFSv4.2 XDR:

```sh
make check-xdr BASE_NFS4_XDR=/path/to/rfc7863.txt
```

The base input can be RFC 7863 text with extraction sentinels or its
already extracted XDR. The check assembles the added feature flag, error,
operation, and dispatch definitions in a temporary directory and
invokes `rpcgen`.
It does not modify the base file.

The GitHub workflow builds and saves artifacts. It does not upload
the draft or publish a website.

## Review

[SPLIT-NOTES.md](SPLIT-NOTES.md) records provenance, intentional
changes from the parent draft, and design limits for author review.
Follow the shared drafting conventions linked from [STYLE.md](STYLE.md).
See [CONTRIBUTING.md](CONTRIBUTING.md) for IETF contribution rules.


## Submission and publication identity

The base remains draft-haynes-nfsv4-flexfiles-v2 and continues its
revision history; the separate layout-named candidate is retired.
The six planned tracks are Trusted Stateids; Requirements; Registry
and six encoding specifications; Base and Chunks; Proxy Server; and
Delta Writes. The encoding track is independent of the consuming
protocols. Proxy and Delta depend on the core, without a dependency
from core to either extension. Base and Chunks form the only
multi-document normative cycle. Exact edges and submission versions
are recorded in the Requirements repository's PUBLICATION-PLAN.md
and PUBLICATION-PLAN.json.
