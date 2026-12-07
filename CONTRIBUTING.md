# Contributing

Issues and pull requests are welcome.

## Development flow

1. Edit `SKILL.md` or a file under `references/`.
2. Run `python scripts/validate_skill.py` and make sure it passes.
3. Update `CHANGELOG.md` for user-visible changes.
4. Open a pull request describing the purpose, the verification method and the target platform.

## Conventions

- Commands must run **as written in Windows PowerShell 5.1**. Attach the actual output for new or changed commands.
- Do not commit tokens, `.env` files, `work/*-token.txt`, or personal absolute paths; mark example paths clearly.
- Write documentation in English.
- Publishing changes must update the rollback instructions in the same pull request.
- Cite external sources with links; do not copy copyrighted assets.

## License

By contributing, you agree that your contribution is released under the [MIT](LICENSE) licence.
