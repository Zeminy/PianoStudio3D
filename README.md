# Piano Studio 3D — Foundation

Requires Unity 6 (6000.x), preferably a fresh **3D Built-In Render Pipeline** project. Create the project in Unity Hub, copy this archive's Assets/Scripts folder into the project's Assets folder, open the default empty scene, and press Play. No manual scene wiring is required. The scripts bootstrap at runtime. Use a Game view of at least 1000 x 700. Input supports legacy Input Manager or installed Input System. If using the latter, enable it in Player settings.

## Implemented
88 procedural keys (A0–C8); mouse and chromatic computer keyboard input; octave selection; synthesized polyphonic tone; key highlighting; seven navigation pages; C-major guided exercise; local progress and volume settings; basic theory content.

## Not implemented
Realistic sampled piano audio, 3D hand models/IK, actual video tutorials, complete learning curriculum, MIDI hardware, backend/accounts, adaptive layout for mobile. Audio is a synthesized approximation, not a recording. The Song library and higher learning levels are placeholders. This is a script starter kit, not an exported executable or complete Unity project. Not compiled or play-tested in Unity in this environment.

## Smoke test
Press Play; click keys; A should play C4, W C#4, J B4 and K C5. Open Learn piano, play A S D F G H J K, verify the scale finishes. Change volume, stop and restart Play, verify progress is retained. Navigate through all seven pages.
