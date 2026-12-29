[Provin](../) / LAPSE

# LAPSE

LAPSE aligns external subtitles with dialogue using an embedded subtitle track or the audio.

**Before you install or upgrade**

LAPSE scans both folders on startup and can overwrite subtitles. This also applies if you used the read-only 2.6.0 package. Back up your subtitles first. Try a small folder before selecting your whole library.

If you use Bazarr, turn off **Enable Automatic Subtitles Audio Synchronization** under **Settings → Subtitles → Processing → Audio Synchronization**. Keep subtitle downloads enabled. LAPSE handles the timing.

## Choose your folders

1. In Umbrel, select writable **Movies** and **TV shows** folders. Point them at the same files your media server uses.
2. Keep each subtitle next to its video and match the base name.

   ```text
   Night Train (2026).mkv
   Night Train (2026).en.srt
   Night Train (2026).fr.srt
   ```

3. Open LAPSE in Umbrel and check **Library** ([screenshot](./library.webp)). The first scan can take hours on a large library.

<img src="guide.svg" width="600" alt="Moving two early subtitles 800 milliseconds later aligns them with the start of each line of dialogue.">

## Review or undo a change

| In Library | What to expect |
| --- | --- |
| **Synced** | LAPSE corrected the timing or found the subtitle already in sync. |
| **Unsure** | The original is unchanged. Review the proposed timing in the separate `.lapse-unsure` file if one was written. |
| **Undo selected** | Restore the original and leave that subtitle alone on future scans. |
| **Sync selected again** | Reprocess the selected subtitles. |
| **Scan now** | Look for changes across both folders. |

By default, LAPSE saves the original as a `.bak` file next to the subtitle. Keep these files for undo. Back up your media folders separately from the app database.

LAPSE watches for new files and rescans every six hours. The package uses strict matching and a minimum shift of 80 ms. Preferences saved in **Settings** take precedence over these defaults.

[Upstream documentation](https://github.com/Schwponaco-org/lapse/blob/main/docs/docker.md) · [Report a packaging issue](https://github.com/killianprovin/umbrel-apps/issues)
