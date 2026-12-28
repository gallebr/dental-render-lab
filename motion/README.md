# CDG Motion Engine — experimental v0.1

Chat input (idea or prompt) -> assistant authors motion/episode.json -> validate -> local TTS -> deterministic SVG frames -> FFmpeg MP4 -> media checks -> human review.

Change motion/episode.json for the next episode. No paid API, deployment, production database or secrets. Public repository: never include patient data or confidential information. Standard GitHub-hosted runner only.

Supported visual templates: tooth, microbes, section, pulp, brush, check, diagram, text. Each scene has narration, headline, accent, caption (1–3 lines), label and visual. Optional values for diagram (normalized 0–1) and focus for text. 3–12 scenes, each 4–8 seconds, 24 or 30 FPS, theme colors editable. New illustrations/visual actions require extending templates; this is not unrestricted text-to-video or an integrated AI Content Factory UI.

Run from repository root with Python 3.12, CairoSVG, NumPy, FFmpeg, font DejaVu and local TTS installed. See workflow for reproducible commands. Output includes scene SVG snapshots, voice report, MP4 and ffprobe JSON. Educational drawings are schematic and not to scale; clinical review before publication. Original procedural graphics and synthesized SFX; no external media copied. Kokoro/Piper model licenses must be checked before commercial distribution. The engine uses SVG/CairoSVG and FFmpeg rather than Remotion/Three.js for this 2D pilot.
