# AGENTS.md — the newDAWn and MXM workspace

This folder, the workspace, holds every newDAWn and MXM repository, and this file is the DOX rail
above them. Where it lives is each machine's own (`E:\newDAWn` on one; see *Disk and build output*).
Claude Code loads it in every session started anywhere below this folder, so it holds only what is
true in all of them. Each repository has its own `AGENTS.md` chain: read that next.

## DOX

- `AGENTS.md` files are binding work contracts for their subtree. There is no `CLAUDE.md`: Claude Code
  reads `AGENTS.md` itself, and a `CLAUDE.md` beside one would be read instead of it.
- Before editing: read this file, then every `AGENTS.md` from the repository's root down to each path
  you will touch. The nearest one controls local detail; no child may weaken a parent.
- After editing: update the closest owning `AGENTS.md`, and any parent or index it affects, when
  purpose, structure, contracts, workflows or the owner's preferences changed. Correct stale text;
  its history and detail move to `NOTES.md`, never just deleted (the owner, 2026-10-06).
- **What moves to `NOTES.md` is the reasoning behind what is still in force**: the why of a rule,
  its measurements, the owner's dated rulings. **A discarded idea or a replaced design is deleted,
  not archived**: no copied old tables, no "until <date> it was…" asides, no "the old X" in
  current text. Git keeps it (the owner, 2026-10-08: "it is a discarded idea that we are never
  gonna use again"). Reasoning that still holds is restated in the current design's terms.
- Make a child `AGENTS.md` when a folder becomes a durable boundary. Sections, in order: Purpose ·
  Ownership · Local Contracts · Work Guidance · Verification · Child DOX Index.
- Keep each file under about 200 lines: commands, rules, decisions and gotchas, not descriptions of
  code that can be read. That is Claude Code's guidance (checked 2026-10-06). History, measurements,
  rationale and worked examples go in the `NOTES.md` beside an `AGENTS.md` (in `newdawn/`, in its
  `docs/`), linked from it; the conventions every plugin keeps are mxm-kit's
  `docs/plugin-conventions.md`. Moving text out never drops it: `ops/dox/check_moved.py` proves it.

## What is here

| Path | What | Repository |
|---|---|---|
| `newdawn/` | The DAW; after version 1.0 (2026-10-25) | `maxmcorp/newDAWn`, private until it is ready (2026-10-06); GPL-3.0 |
| `kit/mxm-kit/` | The shared crates every instrument and the DAW use | `mxm-audio/mxm-kit`, MIT |
| `kit/nice-plug/`, `kit/nice-plug-egui/`, `kit/egui-baseview/`, `kit/baseview/` | Forks: upstream plus each `PATCHES.md`; baseview's (2026-10-07) draws Windows frames a busy host cannot starve; nice-plug-egui's (2026-10-16) lets an editor keep only the keys it uses, the rest going to the host | `mxm-audio`, ISC and MIT/Apache |
| `libs/mxm-macro-osc/` | Plaits' voice and its 24 engines, ported to Rust from Emilie Gillet's MIT code and bit identical to her C++; split from mxm-thanks-eg, public (the owner, 2026-11-05: "since it is done we might as well make it public") | `mxm-audio/mxm-macro-osc`, MIT |
| `libs/mxm-modal-voice/` | Elements' modal voice, its exciters, resonators, reverb and hidden voice, ported to Rust from Emilie Gillet's MIT code and bit identical to her C++ (the owner, 2026-11-05: "And a free rust crate too"); public, with MXM Modal Synth (the owner, 2026-11-05: "publish this synth too") | `mxm-audio/mxm-modal-voice`, MIT |
| `libs/mxm-twf-voice/` | The drums' TWF voice (Targeted Wavetable Filtering), lifted with its history out of mxm-model-drums (the owner, 2026-11-09: "It is ok to make some crates for shared code if there is any"; its name the owner's; public since 2026-11-22, with mxm-model-drums). mxm-twf-synth played it too until 2026-11-10, then took a copy of its own, so keyboard work no longer has to be proved harmless to the drums (the owner: "perhaps make a split in the code?"). **No consumer pays for another's features, in sound or in CPU**, should it have two again | `mxm-audio/mxm-twf-voice`, GPL-3.0 |
| `player/mxm-player/` | MXM Player, the CLAP host the plugins' host tests run in, and in version 1.0 a standalone host (2026-10-25); no new features, player work goes into newDAWn (2026-10-07), but for VST3 hosting, through mxm-kit's `mxm-vst3-host` as in newDAWn (2026-10-09), and tutti projects, its setup saved and opened in the format newDAWn uses (2026-10-21) | `mxm-audio/mxm-player`, GPL-3.0 |
| `format/tutti/` | tutti, the open audio project format (the owner, 2026-10-20): its spec, schema, examples, docs and reference crates; newDAWn is its first consumer, MXM Player its first in version 1.0 (2026-10-25). No file IO in the core, so it builds for the web too | `mxm-audio/tutti`, MIT |
| `instruments/<name>/` (17), `effects/<name>/` (13) | One repository per product | `mxm-audio/<name>`, GPL-3.0; `mxm-twf-synth` (2026-11-09), `mxm-physical-strings` and `mxm-fx-pitch` (2026-11-23), `mxm-multisampler` (2026-11-29) private until they are ready; `mxm-fx-eq-n` public since 2026-10-16, `mxm-modal-synth` since 2026-11-05, `mxm-model-drums`, `mxm-chaos-drums` and `mxm-thanks-eg` since 2026-11-22, out to the beta testers; `mxm-fx-bucket-verb` since 2026-11-28 (the owner: "make it a public part of the collection"), after 1.0, out to the beta testers since 2026-12-01 |
| `tools/mxm-tools/` | The listener, room simulator and measurement harnesses; in version 1.0 (2026-10-25) | `mxm-audio/mxm-tools`, GPL-3.0 |
| `apps/mxm-tracker/` | MXM Tracker, the web tracker: newDAWn's tracker on a phone, in step with it, its songs tutti projects; mainly a trial run of the format (the owner, 2026-10-21); after version 1.0 | `mxm-audio/mxm-tracker`, GPL-3.0, private until it is ready |
| `apps/mxm-tutti-converter/` | MXM tutti Converter: watches folders and converts the projects in them into tutti, like a video proxy generator; Polyend Tracker projects first, any format both ways after, the formats' code in tutti (the owner, 2026-11-03); after version 1.0 | `mxm-audio/mxm-tutti-converter`, GPL-3.0, private until it is ready |
| `apps/mxm-portal/` | MXM Portal: the app that installs and updates the collection and keeps the key; Windows first, for the beta testers (the owner, 2026-11-17); it carries the testers' feedback to the owner, an agent drafting the replies and the owner sending them (2026-11-18) | `mxm-audio/mxm-portal`, private: "It is the paid part of the project" |
| `apps/mxm-vocal-coach/` | MXM Vocal Coach: a desktop singing teacher that listens through newDAWn's live pitch tracker (`newdawn-tune`, a git dependency), with the student's own AI as the coach, in the app or through MCP; its lessons a DOX-like tree (the owner, 2026-11-15 and 2026-11-16); after version 1.0 | `mxm-audio/mxm-vocal-coach`, GPL-3.0, private until it is ready |
| `ws.py`, `ws.cmd` | The workspace tool: one step in every repository at once (below) | this workspace |
| `ops/` | The owner's notes (`notes/todo.md`, `notes/synths.md`) and the split, publishing and move scripts | `mxm-audio/newdawn-ops`, private |
| `wsl/` | The Linux build environments (WSL) and their scripts | this workspace |
| `vm/` | The test VMs on Linux (QEMU and KVM), each built by one script: Windows 11 (Microsoft's 90-day evaluation) and Ubuntu 24.04 with GNOME (2026-11-18) | this workspace |
| `plugin-videos/` | The plugin videos' tool: a Markdown script played on the real plugin in MXM Player, unseen, and recorded; an overlay drawn with Remotion; a timeline for DaVinci Resolve, where the owner records the voiceover (the owner, 2026-12-01); Linux only. The stage it plays on goes up once for a working stretch, the owner told before it goes up and comes down: each flickers their screen | this workspace |
| `collection-tests/` | Tests across every product: `platform-check/`, every plugin played and looked at in MXM Player on Linux, Windows and macOS from the release archives, only what a change reaches (2026-11-18) | this workspace |
| `research/` | The research behind the products: the documents read, the recordings the models are fitted to, and what may cross into a public repository; cited as `research:<path>`, never a build dependency. Copyrighted material in it is saved locally only, never committed (the owner, 2026-10-13: "The rule is that copyrighted research material is only saved locally"). **What we learn of other plugins we analyse lives here alone**, never in a public repository or one that goes public (the owner, 2026-11-23: "dont put information about other plugins we analyse into the public repos. That ALL belong in the research repo"); the ARA SDK and how hosts bind ARA are not that ("Info related to ARA is ok"). Out of `archive/` since 2026-10-13 | `maxmcorp/mxm-collection-research`, private |
| `archive/` | The monorepo (archived on GitHub 2026-10-07; its worktrees' work is on `archive/*` branches); read-only | private |
| `projects/` | The owner's song projects | not in git |
| `rust/` | `RUSTUP_HOME` and `CARGO_HOME` | not in git |

The folder is itself a git repository, the workspace (`mxm-audio/newdawn-workspace`, public, MIT),
which ignores every repository inside it. `repos.txt` lists them all, and `python ws.py clone`
brings the missing ones to a new machine: add a new repository there. Nothing private goes in the
workspace's own files; it is public.

## Working across repositories

The owner works from this folder, not repository by repository (2026-10-06: "doing stuff repo by
repo gets tired real soon"). Start sessions here. Use `python ws.py` (or `.\ws` in PowerShell) for any
step that repeats across repositories, rather than a loop by hand:

- `status`: one row per repository (changed files, unpushed and behind, last commit, the kit and player commits its lock
  pins). Start here. It warns when a copy one repository keeps of another's folder differs from
  it (`COPIES`: the web tracker's of newDAWn's tracker cases, and the round trip's songs each
  way), and **`copy` takes every copy again**, its manifest naming the commit that last changed
  the source. `clone` fetches any repository in `repos.txt` that isn't here.
- `reach`: what each repository's uncommitted or unpushed change reaches: "docs only", "comments
  only", or the packages to test (the changed ones and everything using them). Data a package's
  tests read from outside its folder reaches it too (`READ_BY`: the tracker's shared cases
  newdawn-ui's, the round trip's songs newdawn-protocol's).
- `check`: fmt, then clippy and the fast-tier tests of just those packages, on Linux, where the work is. A
  plugin's `host-tests` (the slow tier) run only on purpose, for an audible change.
- `commit -m "…"`, `push`, `pull`: every changed, ahead or behind repository, with one message.
- `update`: moves each repository's mxm-audio dependencies to their current `main` and relocks;
  every crates.io package stays pinned. `tag` is refused: the only tags are a release's, made by its release build (2026-10-25).
- **`update` and `install` fetch first and refuse a repository behind its upstream**: other
  sessions push from other clones, and a relock or build of an old checkout pairs its old code
  with the new mains (2026-10-15). `pull` it, or merge one that has diverged.
- `install`: bundles every plugin as checked out (release, into the shared `target-shared/`) and
  installs it, CLAP and VST3, in the standard plugin folders, where newDAWn, Bitwig and Ableton
  find it: on Linux this user's (`~/.clap`, `~/.vst3`), on Windows the system's (`C:\Program Files\Common
  Files\CLAP`, `…\VST3`), which this user can write to; `MXM_CLAP_DIR` and `MXM_VST3_DIR` choose others (the owner, 2026-10-16: "Lets
  keep it as standard as possible"). `--only` narrows it to some plugins. A plugin keeps the keys
  it was built with, so a machine catches up with `pull`, then `install`. **Every `cargo xtask
  bundle` installs its plugin there too** (the owner, 2026-10-13: "So the latest ones are always in
  the daw and bitwig"), once the plugin is locked on a kit that has it: mxm-kit's `mxm-xtask`,
  whose `AGENTS.md` has the rules. It goes on past a failure, exits nonzero on one, warns about an
  older copy in a folder newDAWn scans first (`CLAP_PATH`, `VST3_PATH`), and takes a plugin's copy
  out of the per-user CLAP folder, where installs went before, once it is installed. Its factory
  presets go in `%LOCALAPPDATA%\mxm\<plugin id>\factory\<version>\`, where the plugin reads
  them (the owner, 2026-10-28: a data folder, one per version), and into `release`'s archive as
  staged, for the portal to put there (`python -I ws_test.py` tests both).
- `release`: this platform's release of every plugin and MXM Player, as the portal installs them,
  into `target-shared/release/<platform>/` with a `manifest.json` (id, version, commit, SHA-256);
  signed when the signing settings in `ws.py` are set. Refuses a dirty or behind repository.
  `--windows` on Linux makes Windows'. **Linux's links against glibc 2.31 with zig** (`mise install
  zig@0.15.2`, cargo-zigbuild), to run on Ubuntu 20.04 and later; a newer need isn't released.
- `each <command>`: any command in every repository.
- `link kit [player] [format] [<fork>…]` / `unlink`: build against the local mxm-kit, the player,
  the format (tutti), any other repository by its name (`mxm-creative-sampler`) and the forks named (`nice-plug`, `nice-plug-egui`, `egui-baseview`, `baseview`), instead of their main, for one change
  across them and their users, built and checked before any of it is pushed (the owner,
  2026-10-15). `link` writes a marked block into the root
  `.cargo/config.toml`, which Cargo finds from every repository; `unlink` removes it and restores the
  lockfiles `link` changed. `push` refuses while linked. If the kit's version changed, run
  `cargo update -p <crate>` in the repository you build. **While other sessions build here, link
  for the change's repositories alone** (the owner, 2026-11-04: "Scoped patches"): the same patch
  in each one's own git-ignored `.cargo/config.toml`, for a repository another session builds in
  in a worktree of it with its own build folder; the board told; undone before any push, each
  patch deleted and each lock restored and checked for local paths.
- `--only <names>`: repositories, or the groups `newdawn`, `kit` (mxm-kit alone, as in `link` and
  `bump`), `forks` (nice-plug, nice-plug-egui, egui-baseview), `libs` (mxm-macro-osc, mxm-modal-voice, mxm-twf-voice), `player`,
  `format` (tutti), `instruments`, `effects`, `plugins`, `tools`, `apps` (the web tracker, the
  tutti converter).

Each public repository still builds and tests alone from a fresh clone: nothing in one may need this
folder, and its docs must not send a contributor here.

## Contracts across repositories

- **Dependencies follow `main`, locked** (the owner, 2026-10-07: "Stop with all the tagging. It
  makes the CI run... We are in pre-alpha and development speed is more important than
  correctness"). Each `Cargo.toml` names every mxm-audio dependency, the forks included, with
  `branch = "main"`; its `Cargo.lock` pins the exact commit. `python ws.py update` moves a
  repository to the current mains, upstream first: forks, kit, libs, player, the products whose
  crates others use (mono-00, mono-01, poly-06, classic-verb, creative-sampler, bucket-delay), tools, then the
  rest.
  The old tags stay where they are; `test-bundles.txt` still names them, because a fetch clone is
  reused and must not move. A change across repositories is built and tested first with
  `python ws.py link`, which must be undone before any push.
- **A fork patch only applies while it is the newest release.** When upstream publishes a newer
  nice-plug or egui-baseview, Cargo resolves it instead and lists the fork under `[[patch.unused]]`,
  silently dropping our patches (egui-baseview 0.7.2, 2026-10-06). Refresh the fork onto it before
  relocking any plugin; `python ws.py status` warns when a lock shows an unused fork.
- **Work and verify on Linux; test the other platforms later, together** (the owner, 2026-11-12:
  "I now work on linux. I will only boot into windows to test"; 2026-10-06, of the other platforms'
  runs: "These runs takes faaar to long"). Before a push: `cargo fmt --all -- --check`, `cargo
  clippy` and the tests the change reaches, on Linux, once. No Windows or macOS run, and no waiting
  on CI, during the work: those come in one batch when the owner asks, Windows when they boot it. Code stays cross-platform all the same. **For version 1.0 the owner
  has asked** (2026-10-25) for the batch once their per-plugin review is done, and on every release
  candidate (ops' `plans/plan-v1-release.md`); cite that in `MXM_GATE_OK`. Not before: "we are going
  to change them anyway after my per plugin review".
- **CI runs only when started by hand** (the owner, 2026-10-07; tags no longer start it either).
- **Test a minimum, smartly** (the owner, 2026-10-06: "Development time is far more important than
  0 bugs on all platforms at this point"; earlier: "You have a tendency to overtest each step, dont
  do that"). A comment or format change gets `rustfmt --check`; a layout change gets the layout
  tests; otherwise `python ws.py check`. **A gate enforces it**: the PreToolUse hook
  `~/.claude/hooks/no_unnecessary_builds.py` blocks builds and tests on the Mac or in WSL, waiting on
  CI, loops across repositories, any build for a docs-only change, a test or clippy run wider than
  `ws reach`, and the same command again with nothing changed. Only when the owner asks for more in
  the conversation: put `MXM_GATE_OK='<their words>'` in the command. A release is the exception:
  it passes the full gates of `plan-v1-release.md` §3 (the owner, 2026-10-25: "Everything should
  be stable and tested").
- **The platform check runs before a release only** (the owner, 2026-11-18: "And these tests should
  only be done before a release"): `collection-tests/platform-check`, every plugin played and looked
  at in MXM Player on Linux, Windows and macOS from the release archives, and of those only the cases
  the release's changes reach ("If you change a library that multiple plugins are using you should
  test those it regards").
- **Bit-exact pins are Windows'.** Golden digests and recorded renders hold Windows' bits, because
  each platform's maths library rounds differently. Elsewhere a test compares within rounding or
  skips the pin (the owner, 2026-10-06). So the work on Linux checks within rounding, and the bits
  are proved in the Windows batch.
- **One listening page for comparing sounds; don't invent a new one** (the owner, 2026-11-13: "Why
  do you invent a new layout for every new html page where I compare sounds. You already have a
  good template with spectograms and everythong"). Any HTML page where the owner compares sounds
  (recordings against models, run against run) is mxm-twf-synth's `tools/page.py` and
  `page.html`: aligned at the onset, one gain per take, and the four pictures of each sound
  (onset, cycles, whole note, spectrogram with the difference) from mxm-drum-machine's `ab_plot.py`.
  Run it, or extend that template if a page needs something it lacks. Build a different layout
  only for a good reason, and tell the owner the reason first.
- **Look before reporting** (the owner, 2026-11-09: "this kind of visual display of the sounds is
  really helping you ... make it a canonical part of your process", and "I expect we will be
  building a lot of instruments this way"). Whatever renders or measures a set of sounds (models
  against their recordings, an effect's output against its input) ends by drawing the set with
  mxm-tools' `sheets/sheets.py`: every sound beside its siblings, sized for an agent to read whole,
  a pitch check, and the sounds furthest from their siblings framed. Look at every sheet before
  anything about the set reaches the owner: **what one sound has and its siblings do not is suspect
  until explained**; a number the listener ranks low can hide it (the marimba's first sheets found
  nine models 5–15 cents off pitch). A tool prints each picture as `LOOK: <path>`; the hook
  `~/.claude/hooks/look_before_reporting.py` puts the unread ones in the agent's context and holds
  the turn's end once until each is read. A model built from recordings is measured against them
  too, with mxm-twf-synth's `tools/measure.py`, its report listed and held the same way (the owner,
  2026-11-21: "Make sure that the tool gets used and not forgotten").
- **One keyboard language, newDAWn's, in the DAW and every MXM editor** (the owner, 2026-10-06 to
  2026-10-08). The editors read it through mxm-kit's cursor (`mxm_ui::navigation`, engine
  `mxm-keys`), and **one keymap file**: the keymap in use is the one chosen in the folder they all
  read, `<config>/mxm/keymaps/` (`mxm_ui::keymaps`; the owner, 2026-10-12), and **one keymap
  ships**, the key study's, editable (2026-10-13). **F1 shows the keys**
  everywhere, a sheet from the keymap in use that `Escape` closes, and **BACK (`Escape`) cancels
  an edit or a mouse drag**. A change to the keys lands in both, or in neither. The DAW's panel keys and its tracker's note-entry piano sit in the same
  keymap file as host keys, not jobs (2026-10-08): a change to them is the DAW's alone.
- **Never unmap a plugin's library on Linux.** Load every plugin through `mxm_player::entry::load`,
  or a fork of it that keeps its `RTLD_NODELETE` (newDAWn's `newdawn_engine::load_entry`), never
  `PluginEntry::load` directly:
  Rust plugins leave per-thread destructors behind, and glibc 2.39 crashes on them at thread exit.
- **Publishing needs the owner.** Creating a repository, pushing a tag or pushing to a public
  `main` is outward-facing: ask first. **A product out to the beta testers has its repository
  public, and every library it builds on** (the owner, 2026-11-22: "If they are out in beta, their
  repos should also be published"), as a public repository must build from a fresh clone.
- **Every plugin is a CLAP and a VST3; no Linux-only format and no AAX** (the owner, 2026-10-16: "If
  anybody wants the linux specific ones they can make it themselves"). The rules are mxm-kit's
  `docs/plugin-conventions.md` (*Every plugin is a CLAP and a VST3*).
- **Version 1.0 of the MXM collection is in beta, and counts as done** (the owner, 2026-11-20: "V1.0
  is in beta, so we considder it done"): the 25 plugins, MXM Player, mxm-tools and tutti, with the
  beta testers through the portal. The work goes on in newDAWn, the web tracker and the tutti
  converter; the release itself follows ops' `plans/plan-v1-release.md`.
- **Until 1.0 nothing is released** (the owner, 2026-10-06: "We are still in pre alpha and are not
  releasing anything to anybody. No really."): no builds go to anyone but the beta testers, through
  the portal and its beta key (the owner, 2026-11-17: "I really need som beta testers"), and the only tags are a
  release's, one per product (`v1.0.0`). **Versions are `x.y.z`**: major changes, features, bug fixes
  and maintenance (the owner, 2026-11-17). **From 1.0 no release breaks a minor version**: a project,
  a saved state or a parameter id one writes opens in every later release of its major; **and every
  released version stays installable**, for old tracks (the owner, 2026-10-25: "we dont releease
  anything that break minor versions. and older versions should be installable via the portal so
  you can work on old tracks it you want to"). `repos.txt` records `public` or `private` for each repository; the private ones are
  `newdawn`, `mxm-twf-synth`, `mxm-physical-strings`, `mxm-fx-pitch`, `mxm-multisampler`, `mxm-tracker`, `mxm-tutti-converter` and
  `mxm-vocal-coach` (private until they are ready), and `mxm-portal` and `ops` (never public).
- **Licences.** The products are GPL-3.0-or-later and the kit is MIT. "MXM" is the owner's trademark
  (`TRADEMARKS.md` in each product), and contributions go through the CLA.

## Disk and build output

- **Which drive the workspace is on is each machine's own** (the owner, 2026-10-27: "The E disk is
  only for one machine"). Project work stays inside the workspace folder. **On the machine that
  keeps it at `E:\newDAWn`, nothing works on C:** (the owner, 2026-10-06, and 2026-10-25: "nothing
  should work on C at all"): a session's scripts and scratch output go on E: too, never in its
  scratchpad on C:. **Never start a bare `python` (a REPL) as a background task**: with no console it
  writes tracebacks into its log without end, and one filled C: with 953 GB (2026-10-25).
  **One exception, the pitch editor's clean-room worktree, `newDAWn-cleanroom`** (the owner,
  2026-10-16): beside the workspace folder, on its drive, so a `ws link` never reaches its builds and
  the workspace's repository never sees it. It goes, with its `target/`, once its work is merged.
- **On Linux the workspace is `/mnt/workdisk-01/newDAWn`, the drive Windows keeps at `E:`**, so
  Linux builds go below `MXM_BUILD_ROOT` (set in `~/.bashrc`), never into the `target/` folders
  Windows builds in: Cargo trusts file times, and either's output would stand in for the other's.
  `ws` refuses to build on Linux without it (2026-11-11). Linux uses its own toolchain, not `rust/`.
- One build folder per repository, or one shared folder for checks across many. A worktree's own
  folder is the one exception, and goes once its work is merged: **a worktree never builds into
  the folder a checkout of its own repository builds in** (2026-10-16). Cargo knows a workspace
  member by its path inside the repository and trusts file times, so what one built last stands
  in for the other's older edits, silently. The `build_output.py` hook in `~/.claude/hooks` warns,
  blocks on low disk space and lists stale folders. `python ~/.claude/hooks/build_output.py clean
  <folder>` empties one, keeping `bundled/`.
- `cargo xtask fetch` clones the plugins a repository's tests need into `$CARGO_HOME/mxm-fetch`.

## Memory on Linux

- **Start every heavy job in its own memory-capped unit in `heavy.slice`** (the owner, 2026-11-30
  and 2026-12-01): renders, fits, simulations, process pools and `cargo` release builds run as
  `systemd-run --user --scope --quiet --slice=heavy.slice -p MemoryMax=16G -p MemorySwapMax=0 -- <command>`
  (`--unit=<name>` for a service), the cap sized to the job and at most 20G. systemd-oomd watches
  `heavy.slice` (`~/.config/systemd/user/heavy.slice`) and kills the job there when its memory
  stall passes 50 % for 20 s. Anywhere else the job sits in `app.slice` beside the terminal (herdr)
  that holds every session, and oomd kills the slice's largest reclaimer, herdr: on 2026-11-30 for
  the memory bare batches took, on 2026-12-01 for a capped render's own stalls (its cap never
  reached, the slice's pressure at 77 %). **A cap alone does not keep herdr alive.**
- **Before starting one, check `free -g`, `/proc/pressure/memory` and
  `pgrep -af 'render_nylon|run_takes|guitar-sim|xtask|rustc'`.** Start only when *available* is at
  least the cap plus 10G and the memory stall (`some avg10`) is near 0, and run one heavy job at a
  time across all sessions. About 30G is always in use (the Windows VM, the browser, Blender, the
  sessions).
- **Stop your own job on stall time, not `free`**: when `/proc/pressure/memory` `some avg10` passes
  about 20 on two checks running, or *available* falls under 10G (*available* counts page cache
  being thrown out and read again, and stayed over 10G through the 2026-12-01 kill). `--jobs` 4 or
  fewer, 2 beside working agents; `OPENBLAS_NUM_THREADS=1` and `NUMPY_MADVISE_HUGEPAGE=0` inside
  Python pools (numpy asks for huge pages on big arrays, and with THP defrag at `madvise` every
  fault on them compacts memory first). Large outputs go to disk, never `/tmp`, which is RAM.

## Child DOX Index

| Doc | Scope |
|---|---|
| `newdawn/AGENTS.md` | The DAW: its contracts and its own chain; the vision and open questions in its `docs/vision.md`, the decisions in its `NOTES.md` |
| `kit/mxm-kit/AGENTS.md` | The kit's crates, their MSRVs, the design system and theory docs |
| `libs/mxm-macro-osc/AGENTS.md` | The Plaits port: the porting rules that keep it bit identical, the arena, the reference cases |
| `libs/mxm-modal-voice/AGENTS.md` | The Elements port: the porting rules that keep it bit identical, the static zeros, the reference cases |
| `libs/mxm-twf-voice/AGENTS.md` | The drums' TWF voice; mxm-twf-synth keeps its own copy |
| `player/mxm-player/AGENTS.md` | MXM Player and its test harness |
| `format/tutti/AGENTS.md` | tutti, the open audio project format: the spec and its versions, the schema, the examples and conformance fixtures, the docs, the reference crates and the JavaScript package |
| `instruments/<name>/AGENTS.md`, `effects/<name>/AGENTS.md` | One product each, from the shared plugin conventions down |
| `tools/mxm-tools/AGENTS.md` | The listener, room simulator and measurement tools |
| `apps/mxm-tracker/AGENTS.md` | MXM Tracker, the web tracker: the page, its crates in WebAssembly, the round trip with newDAWn |
| `apps/mxm-vocal-coach/AGENTS.md` | MXM Vocal Coach: the lessons, the core, the sound, the coach in the app and through MCP |
| `apps/mxm-tutti-converter/AGENTS.md` | MXM tutti Converter: watching folders and converting through tutti's formats; the plan is ops' `plans/plan-tutti-converter.md` |
| `wsl/AGENTS.md` | The Linux distros, and how to run a repository's checks in them |
| `vm/AGENTS.md` | The Windows and Linux test VMs: building them, resetting them to their clean install, serving files to them, driving their desktops |
| `plugin-videos/AGENTS.md` | The plugin videos' tool: scripts, the unseen stage, the capture and its checks |
| `collection-tests/platform-check/AGENTS.md` | The platform check: its cases, sequences, captures, the selection of what a change reaches, and its report |
| `ops/AGENTS.md` | The split, publishing and move scripts |
