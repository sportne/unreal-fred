# Fredericksburg developer menu

Build the project plugin with UE 5.9 and the Windows C++ toolchain. The project explicitly enables the plugin for local Win64 Play in Editor, standalone play and Development games. Shipping, Test, commandlets and network sessions are excluded. No map or input binding edits are needed.

Press **F10** in the game viewport. Click a control, or use Tab and Enter. **F10**, **Esc** and **Close** return control to the game. Time keeps running. FPS and milliseconds per frame use elapsed wall time over roughly 0.4 seconds while the panel is open.

- **Travel** places the walker at a named viewpoint. **Back** swaps the current and previous poses. Travel and movement changes wait while nearby cells load and a capsule sweep checks the landing. If the floor never loads, the player stays in flight. Use Back or another destination.
- **Regional streets** appear only in `L_RegionalStream`. Sunken Rd and Franklin St land at street level. Shaw Ct opens in flight in the scenery band outside the walking area. Use Back to return. Console shortcuts are `Fred.Dev sunken`, `Fred.Dev franklin` and `Fred.Dev shaw`.
- **Fly** uses the mouse to aim, WASD to move, Q to descend and E to rise. Half and 2x adjust the target speed from 1 to 120 m/s. **Walk** lands on the first clear, walkable surface below, including rooftops. Collision stays enabled in both modes.
- **Time of day** and **Weather** hold the selected point in the level's sequences. Each **Auto** resumes that cycle independently. **Reset sky + view** restarts both cycles at the authored 10 am and partly cloudy opening and restores the original visibility settings. The sky material keeps drifting while a preset is held.
- In the regional city, choose **Rain** under **Weather** for a held overcast sky and a shower. Paving darkens first and puddles build over roughly 18 seconds. Select Clear, Clouds, Overcast or Auto to stop the shower. Puddles drain in about 19 seconds and the surface dries in 35 seconds from fully wet. **Reset sky + view** dries it immediately. [Rain controls and limits](../FredLighting/README.md#regional-rain)
- **Thunderstorm** adds gusts, darker clouds, lightning flashes and thunder. Switch to **Rain** to keep the shower or **Overcast** to let the streets dry. Neither precipitation preset starts automatically. The console equivalents are `Fred.Dev rain` and `Fred.Dev storm`.
- **Trees** hides regional trees for this viewer. Trunks still obstruct movement. **Shadows** toggles dynamic shadows. These controls persist when the menu closes and clear with the session.

The console accepts `Fred.Dev` followed by a control name. Use `Fred.Dev ?` for the list, `Fred.Dev speed 15` for an exact flight speed, and `Fred.Dev status` for a `LogFredDev` snapshot.

## Check a regional Development game

The regional playtest uses a fixed folder. Changing from the generic `UnrealGame.exe` to the project's native `Fredericksburg.exe` changes the executable path inside that folder. The local controls need no inbound access. During this trial the UE 5.9 development game still logged a trace control listener despite `-NoTraceServer`. Leave Windows Firewall settings alone. Prefer the offscreen checks during unattended work.

Use `python -B tools/regional/playtest.py cook --city` to include the streamed map alongside Market Square. Run `python -B Plugins/FredDevMenu/smoke.py --run Saved/LocalPlaytest/Windows/Fredericksburg.exe Saved/menu-review` with a fresh output path without spaces. The script resolves the native game, opens `L_RegionalStream` explicitly and redirects user data to the review directory. Omit `--run <game.exe>` to print the arguments. Use `--check` to recheck a completed run. The test expects regional trees and default dynamic shadows. It checks all three regional destinations and the return to Franklin St from Shaw Ct. Inspect both 720p PNGs for the panel, unobscured street, shadows and sky. Remove the review directory when finished.

The editor-only `Fredericksburg.DevMenu.Keyboard` test sends F10, Tab, Enter and Esc through Slate in an offscreen game. It checks both movement modes, collision, viewport focus and restoration of the cursor, capture and lock settings. With the checkout editor target compiled, run this from the project root in PowerShell. Look for `Test Completed. Result={Success}` for that test in the log. An empty test queue alone does not prove success.

```powershell
$engine = 'C:/Program Files/Epic Games/UE_5.9/Engine'
$project = (Resolve-Path 'Fredericksburg.uproject').Path
& "$engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project /Game/MarketSquare/L_MarketSquare_Main -game -unattended -RenderOffscreen -NullRHI -NoSplash -NoSound -NoLiveCoding -NoTraceServer -UDPMESSAGING_TRANSPORT_ENABLE=false -NoSaveConfig -NoAutoSave '-ExecCmds=t.IdleWhenNotForeground 0,Automation RunTests Fredericksburg.DevMenu.Keyboard' '-TestExit=Automation Test Queue Empty'
```

The standalone Windows test encountered a firewall prompt, so physical mouse capture after a click remains unverified. In an attended session check a button click, dismissal with Esc, mouse look without a second click and F10 after clicking outside the panel. The offscreen keyboard test does not interact with the Windows desktop.

## Inputs

The regional street stops use the project's R12A comparison viewpoints for VGIN buildings 2310642, 2310790 and 2317729 respectively. These are estimated camera positions. Sunken and Franklin begin one metre above the comparison pose for the landing check.

The viewpoints reuse [project camera poses](../../tools/phase4b/streaming/build.py) and the [Chatham route stop](../../tools/phase4handoff/ue_c3_walk.py) from the 2026 Q3 VGIN road centerlines (CC0). Positions are project estimates. Sequence settings follow the [original sky generator](../../tools/unreal/import_sky.py). Tree filtering uses the [R5Forest tag](../../tools/regional/trees/ue_horizon.py). No new media enters the build.
