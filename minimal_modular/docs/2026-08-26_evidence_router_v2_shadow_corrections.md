# Evidence Router v2 shadow corrections

## Study 11 shadow result

Run `cf07f7cb-f2d4-4fd2-a037-9a823d79d780` completed with 20 rows.  The first
18 observations reproduced the source-reported `Cs` and `D` pairs in Table 4.
The profile-reconstruction prompt also admitted two distinct 30-year field
profiles from Figure 5, so the run was not a table-only control.

The pre-recovery router classified 18 observations as `table_reported` and two
as `profile_reconstructed`.  Shadow authority preserved the legacy recovery
stage, which reconstructed four target cells.  The enforcement gate therefore
remains closed.

## Defects identified and corrected

1. Case-sensitive schema aliases `T` and `t` normalized to the same key.  Role
   resolution now preserves exact aliases before applying tolerant matching.
2. The phrase `supplementary cementing materials` produced a non-actionable
   supplementary-file notice.  Supplementary sources now require a source-
   verified DOI, URL, or filename.
3. Post-recovery routing used row-level text evidence before recovered target
   provenance.  Figure recovery and profile reconstruction now write per-target
   provenance, which the router resolves before row-level provenance.

## Next control

Repeat Study 11 with `EXTRACTION_MODE: source_reported`.  This defines the
eligible universe as observations with a source-reported `Cs-D` pair and
excludes profiles that require fitting.  The expected blind result is 18
Table 4 observations, zero recovery candidates, and no supplementary-file
notice.  A manually supplied benchmark count is not required for this control.
