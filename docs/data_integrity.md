# Processed-data integrity

HeteroSignal can create a SHA-256 manifest for selected files under
`data/processed/`. Each entry records the repository-relative path, byte size,
and SHA-256 digest. The manifest also records its UTC generation time and the
number of files included.

## Generate a manifest

From the repository root:

```bash
python scripts/build_integrity_manifest.py
```

The default output is `data/processed/integrity_manifest.json`. To use another
repository root or output path:

```bash
python scripts/build_integrity_manifest.py --root . --output data/processed/integrity_manifest.json
```

The manifest covers files present in `data/processed/` at generation time,
including CSV extracts, provenance sidecars, metrics, predictions, and graph
exports. It excludes the manifest itself to avoid a self-referential digest.

## Verify the complete manifest

Verify every listed file from the repository root:

```bash
python scripts/verify_integrity_manifest.py
```

The command exits with status 1 if a listed file is missing, has a different
byte size, or has a different SHA-256 digest. It prints a JSON report with the
number of checked files and any mismatches. To verify a manifest stored
elsewhere inside the repository:

```bash
python scripts/verify_integrity_manifest.py --root . --manifest path/to/manifest.json
```

## Verify a file

Recompute SHA-256 for an individual file and compare it with the corresponding
manifest entry:

```bash
python -c "import hashlib; p='data/processed/international_indicators.csv'; print(hashlib.sha256(open(p,'rb').read()).hexdigest())"
```

A matching digest confirms that the file's bytes match the version recorded in
the manifest. It does not prove that the source data are accurate, licensed, or
methodologically appropriate; those checks remain separate responsibilities.

## Scope and safeguards

- Only files explicitly discovered under the processed-data directory are
  included; the script does not scan raw data, user directories, or secrets.
- Paths are stored relative to the repository root.
- The utility rejects duplicate paths and paths that resolve outside the root.
- SHA-256 detects accidental or unauthorised byte changes relative to a trusted
  manifest, but the manifest itself must be obtained from a trusted commit.
- A digest is not a digital signature and does not establish publisher identity.
