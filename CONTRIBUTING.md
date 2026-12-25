# Contributing

Thanks for considering a contribution.

## Before opening a pull request

1. Explain the problem or use case and keep the change focused.
2. Add or update tests for behavior changes.
3. Run `python3 -m unittest discover -s tools/motion_vectors/tests -v` from the repository root.
4. Do not present synthetic examples as observations or published model outputs.
5. If adding scientific input data, include the model/version, source citation or URL, coordinate reference system, reference frame, epoch, bearing convention, and applicable license. Do not mix files from incompatible plate-motion models.
6. Keep assumptions visible. Do not silently infer velocities, Euler poles, plate boundaries, or plate identities.
7. Never commit passwords, API keys, private account data, or copyrighted datasets without a compatible license.

## Style

Use the Python standard library where practical, keep error messages actionable, and preserve model/source provenance in outputs.
