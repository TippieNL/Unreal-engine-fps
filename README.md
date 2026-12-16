# DeckShooter (working title)

A single-player first-person shooter for Unreal Engine 5, built on **Low Poly Shooter Pack v6.0** (Infima Games). It targets **Steam Deck** first: 1280×800, a stable 40 FPS, Vulkan on SteamOS.

- Plan and current status: [`docs/TECHNICAL_PLAN.md`](docs/TECHNICAL_PLAN.md)

## Repository rules

- **LPSP is a paid Fab asset. Never push its content to a public repository.** This repo must be private before the project content is committed.
- Binary assets go through **Git LFS** (`git lfs install` before the first commit). See `.gitattributes`.
- The project root is the repo root: `DeckShooter.uproject` sits next to this README.
- Every change to an original LPSP asset is logged in `docs/LPSP_MODIFICATIONS.md`, so future LPSP updates can be merged.
