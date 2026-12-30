# Battle for Middle-Earth 1 Trainer (Version 1.03)

![BFME1 Trainer Version 1.03 Banner](assets/Header_1300x372.png?v=1.03)

A standalone, **local-player-only** memory trainer built for **The Lord of the Rings: The Battle for Middle-earth I (Version 1.03)** (`lotrbfme.exe` / `game.dat`).

Designed for offline single-player campaign and skirmish play, packaged into a single self-contained `.exe` with a compact One Ring smoked-glass interface, live player stats, and clean original-byte restoration via **F12** or on exit.

*(Also verified compatible with Patch 1.08 and Patch 2.22v7.0.24 installations that share the same `lotrbfme.exe` binary.)*

---

## Hotkeys (Local-Player Only)

All cheats filter against `ThePlayerList->m_local`, so AI opponents never benefit:

| Hotkey | Feature | Description |
| :--- | :--- | :--- |
| **F1** | **Increase Resources** | Adds `+100,000` resources (editable in UI) |
| **F2** | **Increase Command Point Limit** | Raises your Command Point limit by `+100` (editable in UI) |
| **F3** | **Increase Power Points** | Adds `+20` Spellbook Power Points (editable in UI) |
| **F4** | **Immortality** | 0 damage + maximizes health to full when hit (summon eggs like Elven/Rohan Allies hatch normally) |
| **F5** | **Instant Units & Upgrades** | 1-frame completion for units, heroes, and upgrades |
| **F6** | **Instant Buildings** | 1-frame construction for both plot-based and builder-constructed buildings |
| **F7** | **Instant Special Powers & Abilities** | Zero cooldown on Spellbook powers and hero/unit special abilities |
| **F8** | **Instant Maximum Veterancy** | Any XP gain immediately promotes your unit or building to max veterancy |
| **F12** | **Restore All** | Disables all active cheats and cleanly restores every original game byte |

---

## Screenshots

![Trainer Showcase](assets/Gallery_1_Showcase_1920x1080.png?v=1.03)

![Hotkeys & Features Reference](assets/Gallery_2_Hotkeys_1920x1080.png?v=1.03)

---

## Usage

1. Download `BFME1_Trainer_v1.03.exe` from the **Releases** page (or build from source using `build_exe.bat`).
2. Launch **Battle for Middle-earth I (Version 1.03)** and start a campaign mission or skirmish match.
3. Run `BFME1_Trainer_v1.03.exe` and accept the Windows Administrator (UAC) prompt.
4. Wait for the status bar to show **Attached: lotrbfme.exe — Verified OK**, then press **F1–F8** in-game (or click any row in the trainer).
5. Press **F12** at any time to restore all original game bytes.

---

## Building from Source

Requires Python 3.10+ with `pillow` and `pyinstaller`:

```bash
pip install pillow pyinstaller
build_exe.bat
```

---

## Security & Network Note

- **100% Offline:** Makes zero network connections and will not trigger Windows Firewall.
- Because it is an unsigned executable that modifies game process memory, Windows SmartScreen or antivirus tools may display a generic warning on first launch.

---

## Terms & Conditions

Developed by **Roxas Smith Solutions** (`RoxasSmithSolutions@proton.me`).

1. **Offline / Single-Player Use Only:** Intended strictly for single-player campaign and skirmish play. Do not use in online multiplayer.
2. **No Warranty:** Provided "as is" without warranty of any kind. Roxas Smith Solutions is not responsible for crashes, save issues, or other damages.
3. **Affiliation:** Independent third-party utility; not affiliated with or endorsed by EA or Middle-earth Enterprises.
