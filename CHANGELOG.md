# Change Log

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/)
and this project adheres to [Semantic Versioning](https://semver.org/).

## Unreleased

### Added

- `add_visibility_measures` and `visibility_spans`, for csgo-ppp's `player_visibility` channel. The first adds `is_line` (`smoke_distance` under `smoke_max`, 40 units by default, a null counting as no smoke) and `is_on_screen` (a line, `is_in_fov_16_9` or with `aspect="4:3"` `is_in_fov_4_3`, and `viewer_blind_seconds` under `blind_max`, 2 by default), in place. The second makes one row per unbroken run of ticks a measure holds for a pair in a round: `tick`, `end_tick`, `duration`, `max_points_clear`, `is_head_clear`, and the `_fixed` ids when the frame has them. They give the same spans as igl-gotv-v2's sightline lab.
- The PII scrubber redacts two FACEIT identifiers. In `convar`, the value of `mp_guardian_bomb_plant_custom_x_mark_location` becomes `"redacted"`: FACEIT servers put their match id there, and the id opens the public match room with every player in it. In csgo-rushb's `team_info` channel, read when a CSDS has it, every `clan_name` that is set becomes `"redacted"`: FACEIT names each team after a player (`team_<nickname>`). Empty names, as Valve matchmaking sends, stay empty. The rows stay. CSDS without the channel scrub as before.

## 3.5.1

### Changed

- Rename the workflows as they show on the Actions tab (CI, Format, Cut version, Publish) with readable run titles; CI runs on pushes and pull requests to master and `ver/**`, so a fork's PR gets CI; one version cut at a time, with a required version input; the version tag is pushed only together with its branch (`git push --atomic`); format skips fork and Dependabot PRs.

## 3.5.0

### Added

- The PII scrubber redacts csgo-rushb's new client-settings columns on `player_personal`: `crosshair_code` becomes `"redacted"`, and `viewmodel_offset_x`, `viewmodel_offset_y`, `viewmodel_offset_z` and `viewmodel_fov` become null. A custom crosshair code is close to unique per player and could link an anonymised player across matches. The rows stay. CSDS without the columns scrub as before.

## 3.4.0

### Added

- The PII scrubber reads csgo-rushb's new `convar` channel (the server settings) when a CSDS has it, and redacts the value of `steamworks_sessionid_server`: the server's Steam session leads back to the exact match, as the share code and demo id do. The setting's row and tick stay, and every other setting is untouched. CSDS without the channel scrub as before.

## 3.3.2

### Changed

- Pin workflow runners to `ubuntu-24.04`.
- Test against pureskillgg-dsdk 4 and pandas 3.
- Build with uv_build 0.13 and run CI on uv 0.13.0.
- Refresh the lock to the newest allowed versions.

## 3.3.1

### Changed

- `movement_angle` is missing while standing still, from `calc_movement_angle` and so from `add_player_vector_derived_columns`. It read 0, the same as moving along +x. csgo-ppp writes it the same way from [csgo-ppp#189](https://github.com/pureskillgg/csgo-ppp/pull/189) on; files written before store 0 there.

## 3.3.0

### Added

- `add_player_vector_derived_columns` adds the ten `player_vector` columns that csgo-ppp computes from the columns read from the demo: `second`, `x_vel`, `y_vel`, `z_vel`, `speed_2d`, `movement_angle`, `movement_angle_diff`, `phi_vel`, `theta_vel` and `ang_vel`. csgo-ppp will stop storing them, and readers compute them on load with this function. It gives the values csgo-ppp writes: motion restarts at every round, a teleport reads as standing still, and `movement_angle_diff` is the look-minus-move angle from -180 to 180, missing when standing still. A file that still stores the columns comes out the same, since they are replaced, not read. `columns` adds only some of them, and `group_by` keeps the matches of a tome apart.
- `player_vector_source_columns` lists the columns to load for them, and `PLAYER_VECTOR_DERIVED_COLUMNS` names the ten.
- `pureskillgg_csgo_dsdk.player_vector` also has each step on its own (`calc_velocity`, `calc_angular_velocity`, `calc_speed_2d`, `calc_movement_angle`, `calc_movement_angle_diff`), which csgo-ppp calls.

### Changed

- numpy is a direct dependency. It was already installed with pandas.

## 3.2.2

### Fixed

- `scrub_csds_pii` keeps a numeric column's dtype when it replaces it with a number: a narrower `player_status.ping` (int16) stays int16 instead of becoming int64. A number that doesn't fit the column's dtype raises instead of wrapping.

## 3.2.0

### Changed

- Depend only on what the package imports: pandas, python-dateutil and python-rapidjson. `pureskillgg-dsdk` (now a dev dependency, for the tests) and `structlog` are no longer installed with it.
- Allow pandas 3. On pandas 3, the scrubbed string columns are the new `str` dtype; the values are unchanged.

## 3.1.1

### Changed

- Harden the deploy workflows.
- Update GitHub Actions to Node.js 24 runtimes.

### Fixed

- `pop_overtime` keeps rows with a missing `round` instead of dropping them.
- `pop_overtime` no longer drops regulation rows that share an index label with an overtime row.
- Document `max_rounds_csgo` for CS2: pass 24 (MR12); the default 30 is CS:GO MR15.

## 3.1.0 / 2026-07-30

### Added

- Scrub `player_chat.text` and cap `rank_update.win_count`.
- `csds_pii_channel_instructions(manifest)` for per-CSDS PII channels.

## 3.0.1 / 2026-06-14

### Fixed

- Stage uv.lock in the version commit.

## 3.0.0 / 2026-06-14

- Migrate to Python 3.11+ (CI test matrix 3.11-3.14).
- Update to pureskillgg-dsdk 3.0 and the new data stack: pandas 2.3, numpy 2, structlog 26.
- Update dev tooling: black 26, pylint 4, pytest 9, pytest-cov 7; remove pytest-runner.

## 2.0.2 / 2026-06-09

- Normalize the package name automatically. (Tagged but not published to PyPI; superseded by 3.0.0.)

## 2.0.1 / 2026-06-09

- Update GitHub Actions to clear Node 20 deprecations. (Tagged but not published to PyPI; superseded by 3.0.0.)

## 2.0.0 / 2024-04-01

- Update dependencies (pureskillgg-dsdk 2, pandas 2).

## 1.2.1 / 2024-03-31

- Update the pureskillgg-dsdk dependency.

## 1.2.0 / 2024-03-31

- Update the pureskillgg-dsdk and pandas dependencies.

## 1.1.0 / 2023-11-18

- Update the pureskillgg-dsdk dependency.

## 1.0.0 / 2022-07-25

- Initial release.
