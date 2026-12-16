# DeckShooter (working title)

A single-player, low-poly first-person shooter for Unreal Engine 5. It is built for **Steam Deck** first: 1280×800, a stable 40 FPS, Vulkan on SteamOS.

**Every asset is made from code in this repo.** Meshes, animation, effects, audio, UI and levels are generated from code and data. There are no third-party assets.

![Test arena](docs/img/scene.png)

- Plan, architecture and status: [`docs/TECHNICAL_PLAN.md`](docs/TECHNICAL_PLAN.md)
- Generated weapons: [`docs/img/weapons.png`](docs/img/weapons.png)
- Generated enemy robots: [`docs/img/robots.png`](docs/img/robots.png)
- Generated environment kit: [`docs/img/kit.png`](docs/img/kit.png)
- Generated props and pickups: [`docs/img/props.png`](docs/img/props.png)

## Content pipeline

```bash
python3 Tools/ContentGen/build_all.py      # generate meshes + manifest into Generated/ (Python 3, stdlib only)
cd Tools/Preview && npm install            # dev tooling, once
node validate.mjs                          # Khronos glTF validation
node render.mjs                            # contact-sheet renders → Generated/preview/renders/
```

`render.mjs` uses Playwright's Chromium.

## Repository rules

- Generated output (`Generated/`) is never committed. It's rebuilt from `Tools/ContentGen`.
- Binary Unreal assets go through **Git LFS** (`git lfs install` before committing `Content/`).
- No third-party assets or plugins. Only first-party engine modules and plugins are used.
