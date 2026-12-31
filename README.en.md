# DevOps / SRE labs in Russian

[Russian guide](README.md) · [Ubuntu checks](.github/workflows/ubuntu.yml) · [Report a problem](https://github.com/pusherka999/devops/issues/new/choose)

Work through 96 terminal lessons over 24 weeks. Follow Pulse, a small Python HTTP service, from its first route and test to containers, monitoring and recovery from an HTTP 502 incident. The lessons are in Russian. The bundled exercises run locally without a learner account.

## Try it from a reviewed checkout on Ubuntu

Use Python 3.10+, Bash, pip and curl. Extra tools and container images may need internet access.

    python3 build.py
    python3 build/DevOps.pyz doctor
    python3 build/DevOps.pyz

## Check an upgrade

With the installed CLI, run `devops export before.json` before updating. After updating, run `devops export after.json` and compare the two files from the repository root.

    python3 tools/check_progress.py before.json after.json

The tool compares completed lesson IDs and note text. It also checks labs, flags, passed weeks, stage resets and score drops using the course loader. It prints counts and never sends data. Exit 0 means no tracked regressions were detected, 1 means a difference needs review, 2 means invalid input. Deliberate edits also trigger review. Keep both backups private and outside the checkout.

## Contribute

Run `python3 tools/test_progress.py` and `python3 tests/course.py build/DevOps.pyz` after building. Include the lesson number, expected result and a minimal reproduction in a pull request. Never attach personal exports.
