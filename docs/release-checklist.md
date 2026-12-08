# v1.0.0 release review checklist

This is a proposed release plan, not authorization to tag or publish.

## Already prepared and verified for M7

- [x] Qualified executable commit `45623d9e33c0f74e564d1655c1691f686061ebfb` and M6-B main tree `4efe373080dc1557ddae2500bf3e2115ddce7d93` identified; executable inputs are identical.
- [x] Ordinary, instrumented, and post-M6-B hosted archives verified by SHA256/ZIP integrity and strict serial/CSV checks.
- [x] Current qualification matrix preserves M5 closure with strict KCSAN FAIL, initialization rollback BLOCKED, deliberate sanitizer detector self-tests NOT_RUN, and historical failure disclosure.
- [x] Kernel A source proven content-identical to the official Linux 6.12.92 archive; exact config and build metadata retained. Kernel B's patch is separate.
- [x] Corresponding-source and evidence assets prepared locally with `SHA256SUMS`; [license arrangement](kernel-source.md), [audit](release-audit.md), [demo](demo.md), and [release notes](release-notes-v1.0.0.md) drafted.

## Owner release decision and publication sequence

1. Review the M7 documentation PR and its required ordinary CI checks. Merge only after approval; record its exact merge SHA as the proposed v1.0.0 release commit.
2. Approve the release scope, the scoped KCSAN limitation, and the simultaneous corresponding-source arrangement. If the owner does not approve, leave the release unpublished.
3. Re-run `(cd release-prep/v1.0.0 && sha256sum -c SHA256SUMS)`; inspect `tar -tf` for both prepared assets and verify their internal `SHA256SUMS`. Copy them to durable release storage.
4. Publish `linux-6.12.92-corresponding-source.tar` **alongside** any Kernel A binary asset at the same release download location. Keep the GPLv2/COPYING and third-party notice visible. Verify downloaded SHA256 values match the prepared values.
5. Create the v1.0.0 tag **only on the reviewed merge commit**, publish the release notes and evidence asset, then verify the public tag, links, download hashes, and source availability. Do not claim the release exists until this succeeds.
6. After publication, consider M8 archival/cleanup separately, with an exact deletion inventory and owner approval. Preserve reusable skills and unrelated files.

**Open at this review boundary:** exact M7 merge SHA, owner's release approval, and uploaded-asset verification. No final tag or GitHub release has been created.
