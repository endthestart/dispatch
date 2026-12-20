# Dispatch repository

- For installation, follow the section for the requested assistant in [INSTALL.md](INSTALL.md). Each integration stands alone. Do not install or launch other assistants as dependencies.
- Change shared manager behavior in `workflow/manager.md` and host-specific routing in `workflow/{codex,claude,opencode,pi}.md`. The worker and verifier role briefs live in the same directory.
- Run `python3 scripts/build.py` after source edits. Keep generated prompts in version control. Keep the Codex and Claude manifests and Pi package versions in sync.
- Run the checks in [README.md](README.md#development-and-tests). The host integration suite uses an isolated loopback model fixture. Report any missing CLIs and distinguish scripted integration checks from real provider runs.
