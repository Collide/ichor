# Roadmap

Ichor is developed as short, frequent `0.x` pre-releases: the protocol
surface may still move until 1.0. This page is the public plan — what
each coming version is for, and where the project is heading.

## Version plan

### v0.1.1 — public polish

- **Language visibility**: teach GitHub Linguist about Blood, so the
  repository page shows the real language of the project instead of
  Python (interim `.gitattributes` plus an upstream Linguist PR).
- **README restructure** around a verifiable "it works" section.
- **Releases ship binaries with SHA-256 checksums** and a one-line
  installer.
- **Clear beta disclaimer** and pre-release labelling everywhere.
- **Changelog discipline**: fancy, honest, and free of internal
  references.
- **Port validation** against UnrealIRCd's own test suites before any
  federation work.
- **Smart URL handling** so clone/install instructions work on both the
  self-hosted origin and the GitHub mirror.

### v0.2.0 — technical depth

- **Protocol coverage to 100%** of what is promised: a re-runnable
  machine-checkable inventory (command → test table in
  [PROTOCOL-COVERAGE.md](PROTOCOL-COVERAGE.md)).
- **Machine-readable conformance matrix** (JSON) mapping every protocol
  MUST to its test.
- **Real measurements, not projections**: capacity under burst, RAM per
  connection, latency percentiles.
- **Benchmarks against other IRC daemons** (Ergo, InspIRCd, Solanum and
  friends), not only one upstream.
- **Native TLS, post-quantum key exchange**, and `std.crypto` usage.

### v0.3.0 — federation

- **First real S2S link**: run Ichor as a leaf (then a hub) against an
  existing UnrealIRCd network — validated in the lab topologies first,
  then exposed carefully.
- **Join a federation relay** for discovery, gossip and health checks.
- This is the first version where real users of an existing network can
  see our node.

### Toward 1.0

- Security audit, stable protocol surface, operational maturity.

## From integration to an independent mesh

The long-term direction, in stages:

1. **Integration** — Ichor instances linked via S2S into an existing
   network: real interoperability, our protocol core talking standard
   IRC to UnrealIRCd.
2. **Network identity** — decide how the network is addressed. Open
   options: a dedicated host under our own infrastructure, a dedicated
   tree inside a European sister network, or a neutral domain of its
   own. **Not decided yet** — written down here so the decision stays
   visible.
3. **Growing the tree** — more Ichor servers linked below ours (small
   instances on rented machines), forming a tree with our node as a
   hub.
4. **Mesh transport** — a relay-based transport (QUIC plus MQTT modes)
   for discovery, gossip and edge devices, so low-power nodes can join
   the mesh efficiently.
5. **Independence** — a self-governed network that runs entirely on our
   own product end-to-end: separated in brand and governance, while
   staying interoperable with the wider IRC world.

## Cadence

Every release goes through the same checklist before it reaches the
public mirror: green gates, leak sweep, changelog entry, and a human
review. Activity is continuous; releases are cut from a clean, reviewed
staging tree.
