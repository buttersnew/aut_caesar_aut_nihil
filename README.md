# Aut Caesar Aut Nihil

![Aut Caesar Aut Nihil](https://raw.githubusercontent.com/buttersnew/aut_caesar_aut_nihil/main/website_content/images/acan_logo_gold.png)

**Aut Caesar Aut Nihil** (Latin for "Either Caesar or Nothing") is a comprehensive modification for Mount & Blade: Warband set in the Roman Empire as of 68 A.D. This mod offers a deeply immersive experience, allowing players to navigate the intricate political, economic, and military landscape of the era.

Empires, like humans, are born, grow, and eventually die. But their ideas can survive. This mod explores the enduring legacy of the Roman Empire, a testament to the heights of civilization, governance, and order that continues to echo through time.

---

## Table of Contents
- [About the Mod](#about-the-mod)
- [Key Features](#key-features)
- [Installation](#installation)
- [Official Handbook](#official-handbook)
- [Official Website](#official-website)
- [Troubleshooting](#troubleshooting)
  - [Fix of females not taking damage in battles for Mac and Linux users](#fix-of-females-not-taking-damage-in-battles-for-mac-and-linux-users)
- [Credits](#credits)
- [For Developers](#for-developers)
  - [Repository Structure](#repository-structure)
  - [Build Process](#build-process)
  - [Typical Edit Cycle](#typical-edit-cycle)
  - [Continuous Integration (GitHub Actions)](#continuous-integration-github-actions)

---

## About the Mod

*Aut Caesar Aut Nihil* transforms the world of Calradia into the Roman Empire and its surrounding territories. Players can rise from a humble citizen to a powerful senator, a legionary commander, or even the Emperor himself. The mod focuses on historical detail and complex gameplay mechanics, offering a unique sandbox experience.

Engage in deep political intrigue within the Roman Senate, manage your own latifundia and estates, establish trade routes to India, and lead legions into battle with historical formations. The world is rich with unique quests, special locations, and hundreds of historical and original NPCs that bring the era to life.

## Key Features

*   **Roman Government:** Experience a detailed simulation of the Roman government, including the roles of Emperor, Governors, Legates, and the Senate.
*   **Deep Economy:** Manage imperial and personal budgets, engage in trade with far-off lands like India, lend money, rule settlements, and build workshops or vast *latifundia* (estates).
*   **Extensive Factions:** Interact with dozens of Major, Minor, and Rebel factions, from the mighty Parthian Empire to the tribal kingdoms of Germania and Britannia.
*   **Religion and Piety:** Convert to Christianity, Judaism, or various pagan pantheons. Your piety and religious choices have a tangible impact on gameplay.
*   **Dozends of new Quests:** Embark on the Roman main story, a linked series of quests, or discover dozens of special and generic quests that offer unique challenges and rewards.
*   **Hundreds of named NPCs:** Meet hundreds of unique, named NPCs, including historical figures, companions, faction leaders, and special characters who drive the narrative.
*   **Advanced Battle Mechanics:** Command your troops using formations like the *Shield Wall* and *Wedge*. Experience morale shocks, pre-battle actions, and challenging multi-ladder, multi-directional sieges.
*   **Special Locations:** Discover and explore dozens of unique locations, including Rome, Alexandria, the Pyramids, the Valley of the Kings, and hidden sacred places.

## Installation

1.  Navigate to the official website [Aut Caesar Aut Nihil](https://buttersnew.github.io/aut_caesar_aut_nihil/).
2.  Download the latest `ACAN-vX.X.X.X.zip` file (recommended to download the stable release).
3.  Extract the contents of the zip file.
4.  Move the resulting `Aut_Caesar_Aut_Nihil` folder into your Mount & Blade: Warband `Modules` directory (e.g., `C:\Program Files (x86)\Steam\steamapps\common\MountBlade Warband\Modules`).
5.  Launch Mount & Blade: Warband, and select "Aut Caesar Aut Nihil" from the module dropdown menu.

## Official Handbook

For a complete and detailed guide to every feature in the mod, please refer to the **[Official Handbook](./docs/handbook/aut_ceasar_aut_nihil_handbook.pdf)**. This document covers everything from game concepts and politics to a full list of quests and special NPCs.

## Official Website

The official website of [Aut Caesar Aut Nihil](https://buttersnew.github.io/aut_caesar_aut_nihil/) contains the download links of the latest stable release and the latest development release. it is hosted with github-pages.

This issue occurs because the Mac and Linux versions of the *Mount & Blade: Warband* engine fail to read custom skeleton hitbox data from a mod’s local folder. Instead, the engine defaults to the native game's hitboxes. Because the female characters in this mod use a custom skeleton, they end up with no registered hitboxes and become completely invincible.

To resolve this, the custom `skeleton_bodies.xml` file from the mod must be manually copied into the main game's root data folder.

---

## Troubleshooting

### Fix of females not taking damage in battles for Mac and Linux users

Reason: Warband engine on Mac and Linux does not read custom skeleton hitbox data from a mod's local folder. Instead, it defaults to the native game's hitboxes. Because the female characters in this mod use a custom skeleton, they end up with no registered hitboxes and become completely invincible.

**Step 1: Locate your Warband Installation Directory**
Open your file manager or terminal to find the main *Mount & Blade: Warband* game folder:

*   **macOS (Steam Default Path):**
    `~/Library/Application Support/Steam/steamapps/common/MountBlade Warband/`
    *(Note: The `Library` folder is hidden by default. In Finder, click **Go** in the top menu bar, hold the **Option (⌥)** key, and click **Library** when it appears).*
*   **Linux (Steam Default Path):**
    `~/.local/share/Steam/steamapps/common/MountBlade Warband/`

**Step 2: Back up the Original Game File**
1. Inside the main `MountBlade Warband/` folder, open the **`Data`** folder (this is the base game’s data folder, not the mod's).
2. Locate the file named **`skeleton_bodies.xml`**.
3. Rename it to `skeleton_bodies_backup.xml` so you have a backup of the vanilla file.

**Step 3: Copy the Mod's Custom File**
1. Navigate back to your main game folder, and go to **`Modules/Aut_Caesar_Aut_Nihil/Data/`**.
2. Locate and **copy** the **`skeleton_bodies.xml`** file inside this folder.

**Step 4: Overwrite the Main Game File**
1. Go back to the base game's **`Data`** folder (`MountBlade Warband/Data/`).
2. **Paste** the copied `skeleton_bodies.xml` into this folder.

Once this file is in place in the main game's `Data` folder, the engine will correctly load the custom skeleton hitboxes, and female characters will take damage normally in battles.

---

## Credits

### Contributors
A huge thank you to everyone who has contributed to the development of *Aut Caesar Aut Nihil*:

*   **@lilibyiumb:** 2D art and textures
*   **@migdeu19:** Models, Research, Historical Advice
*   **@wlodoviecus:** Scenes, Research, Historical Advice
*   **@oliver:** Models, Scenes, Support
*   **@ali04681:** Writing
*   **@odysseus** Faces, Writing
*   **@Northwind:** Writing
*   **@swissgoblin:** Sounds and Writting
*   **@minuucios:** Models, Textures
*   **@possiblyyourgrandpa:** Sounds (Voice Orders)
*   **@rafa666:** Scenes, Models
*   **@Arzelle:** Models
*   **@Dmitry1945:** Scenes
*   **@mamonexus:** Textures
*   **@tocan:** Coding
*   **@frankbourne:** Testing
*   **@BanDHMO:** Writing (Quests, Events)
*   **@adriankowaty:** Writing, Support
*   **@federicomancinelli:** Quest Writing, Support
*   And to **everybody** who ever wrote a meaningful bug report!

### Inspiration & Acknowledgements
We stand on the shoulders of giants. Special thanks to the creators of these mods for their inspiration and resources:

*   [457AD Last year of the Western Empire](https://www.moddb.com/mods/457ad)
*   [ANCESTORS 2112BC](https://www.moddb.com/mods/time-of-new-chances-ancestors-2112-bc-bronze-age-mod)
*   [Bellum Imperii](https://www.moddb.com/mods/bellum-imperii)
*   [Imperial Rome](https://forums.taleworlds.com/index.php/topic,333982.0.html)
*   [Mount and Gladius](https://www.moddb.com/mods/mount-and-gladius)
*   [Romae Bellum](https://forums.taleworlds.com/index.php/board,318.0.html)
*   [Rome at War](https://forums.taleworlds.com/index.php/board,307.0.html)
*   [Brytenwalda](https://forums.taleworlds.com/index.php/board,189.0.html)
*   [Diplomacy](https://forums.taleworlds.com/index.php/board,176.0.html)

### Open Source Projects (OSP) & Assets
This mod utilizes various Open Source Projects and assets from the community:

*   **Polished Landscapes** ([Link](https://forums.taleworlds.com/index.php?topic=122423.0))
*   **Gold and Iron Mines** ([Link](https://forums.taleworlds.com/index.php/topic,322815.0.html))
*   **rubik's worldmap** ([Link](https://forums.taleworlds.com/index.php/topic,251355.0.html))
*   **Native Scene Replacement** ([Link](https://forums.taleworlds.com/index.php/topic,320580.0.html))
*   **9 Timurid Yurts** ([Link](https://forums.taleworlds.com/index.php/topic,379895.0.html))
*   **Crusaders Way to Expiation** ([Link](https://forums.taleworlds.com/index.php/topic,337081.0.html))
*   **AlphaDelta's Ancient warriors pack**
*   **Ambient Soundtrack Warband**
*   **Map Icons Pack**
*   **I want to eat food**
*   **ULTIMATE COMBAT OSP**
*   **Grandmasters Shaders** (Basic Seasons & Wind effects)
*   **Spec life 0.8**
*   **Stylize HUD mini-interface** by FALX
*   **box prop** by Red_Serf
*   **Roman Models Extravaganza 1.0.9** ([Link](https://steamcommunity.com/sharedfiles/filedetails/?id=1506238217&searchtext=models))

---

## For Developers

This section provides guidance for developers and contributors working on the repository. The mod is built using [W.R.E.C.K. version 1.1.4](https://forums.taleworlds.com/index.php?threads/warband-refined-enhanced-compiler-kit-v1-0-0-mar-01-2015.325102/post-9791153), a Python-based enhancement of the native module system.

### Repository Structure

The repository is organized into several key directories:
-   `Aut_Caesar_Aut_Nihil/`: Contains the compiled module data and game assets (text files, textures, shaders, music, etc.). The compiler does not write here directly: it exports to the Warband `Modules` folder set in `module_system/compile_config.ini`, and the result is copied here (see `copy_folders_to_github`).
-   `module_system/`: The heart of the mod's development. It contains the Python 3-compatible compiler scripts (`compile.py`, `compiler.py`), data definitions (`module_*.py`), and constants (`header_*.py`).
-   `docs/handbook/`: Source for the official handbook PDF.
-   `data_sourcefiles/`: Definitions for flora and skyboxes.
-   `website_code/`: Source code for the official mod website (pages, styles, CI snippets, vendored JS).
-   `website_content/`: Website assets (images, gallery screenshots, data files).
-   `aux_functions`: python auxiliary functions, like generating companion visualizations for the website.

### Build Process

**Environment Requirements:**
*   **Python 3.x:** The module system is compatible with Python 3. A modern version (3.8+) is recommended.
*   **fxc.exe:** On Windows, the DirectX HLSL compiler (`fxc.exe`) is required for compiling shaders. A copy is included in `Aut_Caesar_Aut_Nihil/`.

**Compiling the mod**
*   **Export folder:** Set the `[main]` and `[dev]` paths in `module_system/compile_config.ini` to your own Warband `Modules` folders. `profile = auto` follows the git branch: `main` exports to the release module, every other branch to the dev module; set `profile` to `main` or `dev` to force one. With `sync = true`, a successful compile also mirrors the whole export folder to the Steam installation configured in `sync_target`. A failed sync only prints a warning and the compilation still succeeds.
*   **Compile Module:** Run the compiler from `module_system/`:
    ```sh
    cd module_system
    python compile.py tag nested_loops
    ```
    Compile twice after adding, removing, or reordering entries, because some constants use the IDs of the previous compile. `compile.bat` (run from the same folder) is an interactive wrapper that recompiles on every key press.
*   **Compile Shaders:** Run the shader compiler from the mod folder:
    ```sh
    cd Aut_Caesar_Aut_Nihil
    .\fxc.exe /nologo /D PS_2_X=ps_2_b /Tfx_2_0 /Fomb.fx mb_src.fx
    ```
    `compile_fx.bat` is the interactive wrapper for this.

### Typical Edit Cycle

1.  **Edit Data:** Modify the Python files in `module_system/` (e.g., `module_items.py`, `module_dialogs.py`).
2.  **Compile Module:** Run the module compiler to export your changes as text files to the folder selected in `compile_config.ini` (and, with `sync = true`, mirror them to the Steam module folder).
3.  **Fix Errors:** Address any errors reported by the compiler, even if it also prints `COMPILATION SUCCESSFUL`. The output often provides helpful hints about file names and line numbers for issues like missing commas or parentheses.
4.  **Compile Shaders (if needed):** If you've edited `mb_src.fx`, run the shader compiler.
5.  **Test:** Launch the mod in Warband to test your changes.
6.  **Commit:** A commit that changes the game carries a player-facing `Changelog:` trailer; the `.githooks/commit-msg` hook blocks it otherwise. See `AGENTS.md` and `.claude/skills/changelog/SKILL.md`.

### Deployment (GitHub Actions)

This repository uses GitHub Actions to automate releases and website deployment.

*   **`create-pre-release.yml`:**
    *   **Trigger:** Pushing a change to `version.txt` on the `develop` branch.
    *   **Action:** Automatically creates a zipped archive of the `Aut_Caesar_Aut_Nihil` folder, drafts a new pre-release on GitHub, and uploads the mod zip and the handbook PDF as assets.

*   **`create-release.yml`:**
    *   **Trigger:** Pushing a change to `version.txt` on the `main` branch.
    *   **Action:** Automatically creates a zipped archive of the `Aut_Caesar_Aut_Nihil` folder, drafts a new stable release on GitHub, and uploads the mod zip and the handbook PDF as assets.

*   **`update-release-notes.yml`:**
    *   **Trigger:** A push to `docs/changelog/*.md` on `develop` or `main`.
    *   **Action:** Copies the changelog into the matching GitHub release (`v<version>`). Both release workflows also use `docs/changelog/<version>.md` as the release body when the file exists.

*   **`static.yml`:**
    *   **Trigger:** A push to `website_code/` or `website_content/`, the completion of the `create-release`/`create-pre-release` workflow, or manual dispatch.
    *   **Action:** Assembles both folders into a `_site/` directory and deploys that to GitHub Pages. It dynamically generates download links on the website based on the latest GitHub releases (one for pre-releases, one for stable releases).
