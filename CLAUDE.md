# How to Fish – VanillaLikeQoLPack modpack

Thunderstore modpack for *How to Fish* (Steam app 4001890, BepInEx 5 through r2modman). Package
`AviDKaos-VanillaLikeQoLPack`. It has no code: `thunderstore/manifest.json` lists the mods as dependencies. The folder
keeps its working name, `AviDKaosModpack`.

## Goal (agreed with the user, 2026-11-04)

One install with all of the user's quality-of-life mods on Thunderstore, and only those plus BepInExPack.
`DevToolsUnlocked` stays out on purpose (a testing tool with cheats, user's decision 2026-12-05): it's in `EXCLUDED`
in `tools/update_pack.py`, so the script doesn't add it back. No config files. Upload it
with the categories **Modpacks** and **AI Generated**.

## Layout

- `thunderstore/manifest.json`, `thunderstore/icon.png`, `README.md`, `CHANGELOG.md`: the four files of the zip, at its root.
- `tools/update_pack.py`: checks the pinned versions, updates them and builds the zip. Standard library only, but it needs `curl`.
- `tools/make_icon.py`: draws the original 256x256 icon. Never ship game art.

Run tools with `..\FastBuy\.venv\Scripts\python.exe -I`, which has Pillow.

## Releasing a pack version

1. Publish the mod first: a dependency has to exist on Thunderstore.
2. `python -I tools/update_pack.py` shows what changed. It warns when a mod isn't in the community list yet. That list is
   cached and lags behind an upload, and the mod managers read it, so wait for it before uploading the pack.
3. `python -I tools/update_pack.py --apply` updates the manifest and changelog and builds `dist/VanillaLikeQoLPack-<version>.zip`:
   patch for new mod versions, minor when a mod joins or leaves. For a new mod, also update the README's mod table and
   controls and the manifest description, then run `--build`.
4. Commit, then the user uploads the zip to Thunderstore (team AviDKaos) with the two categories above. A version can't be re-uploaded.
5. With the user's OK (`gh api user --jq .login` must be AviDKaos): annotated tag `vX.Y.Z`, `git push origin vX.Y.Z`.
   No GitHub release: the zip has no code.

## How r2modman treats the pack (read in its code, 2026-11-04)

- With the `Modpacks` category, installing the pack uses the exact versions in the manifest, even if that downgrades a
  newer mod in the profile. Without it, r2modman would use the latest versions.
- "Update all" always takes the latest versions, so a pack that lags behind doesn't hold anyone back.
- `BepInEx/config` isn't tracked: config files in a package overwrite the player's on every install or update and
  stay after uninstalling. That's why the pack ships none, and keybinds live in those config files.

## Compatibility of the mods

- GUIDs are all different. Harmony targets only overlap on `RebindActionUI.OnEnable`, a postfix in three of the mods,
  and `SlotMachine.OnRollFinished`, a postfix in SlotMachineSkinNames and BetterSkinRolls.
- BetterSkinRolls isn't purely client-side but still works in any lobby: with a modded host the whole lobby sees the
  filtered wheel, with a vanilla host only the roller's side changes. It has no keys.
- Keyboard: K and U (skin menu), Left Shift (x10 at a bait shop), Left Alt (hotbar).
- Controller: BetterShop and EasyHotbarOrganization share D-pad Down. One reacts to the buy button, the other to slot
  input (see `..\EasyHotbarOrganization\CLAUDE.md`).
- Adding other authors' mods was rejected: `FlabasGeezahs-HTFBulkBuy` and `PonyFisher-Skin_Checklist` overlap with
  these mods, and the pack promises that it works in any lobby.

## Testing

The Dev profile (`%APPDATA%\r2modmanPlus-local\HowToFish\profiles\Dev`) has the zip imported as
**"VanillaLikeQoLPack (Dev)"**, with `r2modman-mod-dev:import-mod`. That only checks the entry, since a local import
doesn't download dependencies. The real test is installing the published pack into a new, empty profile.

## Conventions

- Publish only as AviDKaos. No real name, personal account or email, or local paths in tracked files, commits or packages.
  Repo-local identity `AviDKaos <350917290+AviDKaos@users.noreply.github.com>`.
  Remote form `https://AviDKaos@github.com/AviDKaos/VanillaLikeQoLPack.git`.
- GitHub About: "How to Fish mod (BepInEx): …", Thunderstore page as website once published, topics how-to-fish,
  bepinex, thunderstore, unity-mod.
- No Claude attribution lines in commits. Ask before pushing or publishing.

## Status

- 1.0.0: published on Thunderstore, tag `v1.0.0` (2026-11-18).
- 1.1.0: adds BetterSkinRolls 1.0.0. Published on Thunderstore, tag `v1.1.0` (2026-12-05).
- 1.1.1: hotfix versions of BetterShop, BetterSkinRolls, EasyHotbarOrganization and VanillaLikeSkinChecklist. Published on Thunderstore, tag `v1.1.1` (2026-12-09).
