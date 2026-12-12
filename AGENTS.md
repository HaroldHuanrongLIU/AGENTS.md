# Maintaining this repository

These instructions apply only when maintaining this guide collection. For global use, link one file from `guides/` as described in [README.md](README.md).

- Edit [English](guides/AGENTS.en.md) and [简体中文](guides/AGENTS.zh-CN.md) together. Align each rule's scope, strength, triggers, exceptions, and references.
- Treat rule changes as behavior changes. Check affected scenarios and keep both READMEs consistent with the guides.
- Before delivery, run `python3 scripts/validate_guides.py` and review semantic parity separately. Keep the root files for repository maintenance only.
