# The film — `media/resonate-synthesis-film.mp4`

One 78-second vertical film (1080×1920, 30 fps, stereo) that combines the four
artworks in `assets/art/` and the ideas in the main README.
Nothing is keyframed by hand. A small simulation produces every movement, number and sound.

## Structure

| time | artwork | idea | what you see / hear |
|---|---|---|---|
| 0–7 s | — | title | a spine of light grows; 72 oscillators drift as scattered dust; plucks fall like rain |
| 7–20 s | `01-split-mind` | *most systems quietly eat themselves* | coupling ramps up ungoverned → the oscillators lock into one rigid clump, the image feeds on its own echoes and drains of colour, the HUD flags **COLLAPSE**; the plucks merge into one hammering chord. At 17.5 s the governor switches on. |
| 20–33 s | `02-coupled-eyes` | **κ — coupling** | each eye has its own oscillator population; filaments light up between them when their phases agree |
| 33–48 s | `04-coherence-ring` | **C — coherence**, then **H — entropy injection** | the gem ring turns at a speed set by live coherence; a focus pull; then the system drifts toward lock-in again, and the governor fires bursts of entropy (glitch, sparks, bright grains) |
| 48–62 s | `03-observer` | *a tiny governor nudges every system back to the sweet spot* | galaxies, atom and wormhole turn; circuit pulses travel out from the eye; the governor loss is written out |
| 62–78 s | all four | *many agents, one meta-governor* | the observer folds into a medallion and joins the other three around a core; the threads between them brighten when their phases align; the chord resolves to A major |

Each artwork leads into the next through its own pupil: the camera dives into one eye and comes out of the next.

## What drives it — `sim.py`

This is an **illustrative analogue** of the README's three scalars. It uses the Kuramoto model of
coupled oscillators, the standard toy model for synchronisation:

```
dθᵢ = [ωᵢ + K·r·sin(ψ − θᵢ)] dt + √(2D) dWᵢ
```

| README scalar | analogue in the film |
|---|---|
| κ, coupling strength | `K`, the Kuramoto coupling |
| C_int, selective coherence | `r = |⟨e^{iθ}⟩|`, the order parameter. The README defines C_int as a participation ratio; `r` is used here because you can *see* it as clustering. |
| H, entropy flux | normalised Shannon entropy of the phase histogram |
| entropy injection | `D`, phase-noise intensity |

The governor is a feedback controller shaped like the README's loss
`λ₁(κ − κ*)² + λ₂(C − C*)² − λ₃H`. It pulls K toward κ*, pulls r toward C*, and raises D
when H gets too low or r overshoots. The κ / C / H numbers in the on-screen HUD are read live from this
simulation, and the screen says so ("live sim · kuramoto analogue").
They show how the idea behaves. They are not measurements of a trained model.

## The YouTube cut: `media/resonate-synthesis-film-16x9.mp4`

The same 78 seconds in 1920×1080, with narration. Every frame is recomputed for landscape, not cropped
from the vertical version:

- **Layout.** The art stays at full height on a stage right of centre. Captions, the κ / C / H labels,
  the governor-loss card and the HUD move to a text column on the left. Beyond the edges of the
  portrait artworks, each piece continues as a dim, blurred mirror of itself rather than black bars.
- **Transitions.** The pupils still glide to the centre of the frame for every dive and emerge.
- **Finale.** The four medallions gather around the meta-governor on the stage.

`render.py --aspect 16x9` selects this layout; the default `9x16` layout is unchanged.

**Narration.** The voice is ElevenLabs "Victor", model `eleven_v4`. The takes, with their per-word
timings, are in `assets/voiceover/`. `voiceover.py` builds the soundtrack:

- it places each line on the timeline, with the captions retimed to follow the voice;
- it tightens a few silent pauses and speeds up four long lines by 4–8 % (rubberband, pitch unchanged), so the voice
  fits the picture with a breath of at least 0.3 s between lines;
- it levels every line;
- it rebuilds the music bed with the label blips moved to the new label times;
- it ducks the music under the voice (mids and highs −8.5 dB, lows −4 dB);
- it brings the mix to −14 LUFS / −1.5 dBTP, which YouTube leaves as is;
- it writes timed subtitles (`media/resonate-synthesis-film-16x9.srt`) from the word timings.

```bash
video/build_youtube.sh                    # ~10–15 min on 4 cores
```

**Publishing note.** ElevenLabs content generated on the free plan has
[no commercial licence and must carry "elevenlabs.io" or "11.ai" in its title](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform).
That stays true if the account is upgraded later. So:

- Use a title such as `Resonate.S.ynthesis — the unified film (voice: elevenlabs.io)`.
- Don't monetise the video.
- For a monetised channel, regenerate the takes on a paid plan, then rebuild.

The end card also credits the voice.

## Rebuild

```bash
pip install -r video/requirements.txt     # numpy, opencv-python-headless, pillow; ffmpeg on PATH
video/build.sh                            # vertical film, ~10–20 min on 4 cores
video/build_youtube.sh                    # narrated 16:9 cut
```

`render.py --stills 10,24,37` writes preview PNGs to `video/build/stills/`. Add `--aspect 16x9` for the landscape layout.
Fonts: Inter / Inter Display and JetBrains Mono. If they're missing, DejaVu Sans is used instead.
