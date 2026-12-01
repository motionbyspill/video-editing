# Prompt: Luxury Lifestyle Recap — Edit + Color Grade

Reference style: fast-cut, first-person "trip / lifestyle recap" reels (ski trip, supercars, villas, group dinners). Both references were analyzed. Measured numbers are in the notes at the end.

---

## THE PROMPT (copy everything below this line)

You are a senior short-form video editor and colorist. Edit my raw clips into a **15–30 second lifestyle recap reel** and give it a **muted, filmic, premium "luxury vlog" color grade**. Follow every spec below.

### 1. Format
- Delivery: **9:16 vertical, 1080×1920, 25 fps** (also export a 4:3 / 16:9 version if I ask for it). H.264 at a high bitrate, AAC audio.
- Length: **15–30 s of content**. Add an optional 2–4 s end card with my handle on a near-black navy background (#0E0F1A).

### 2. Story structure
Tell it like a day/trip in chronological order. Don't use a talking head:
1. **Hook (0–1.5 s):** the most striking or playful shot (e.g. someone lying in the snow, a car reveal, a hotel window view). Put a bold title on it, like `SKI TRIP 2026` / `DUBAI WEEK`: a heavy condensed sans, all caps, white or icy blue with a soft glow or drop shadow, placed centered over the subject.
2. **Arrival / establishing:** architecture, the hotel exterior, a car on the road, a wide landscape, a city skyline at dusk.
3. **Activities:** POV selfies (helmet, goggles), animals, cars, gym, pool. Lean on candid, imperfect, energetic moments.
4. **Food & evening:** chef plating, a steak landing on the table, glasses clinking (a "cheers" shot is a must), the hotel bar.
5. **Night / party climax:** close, shaky, laughing faces, hands dancing toward the lens, light motion blur.
6. **Outro:** a final calm or wide shot, then the end card.

### 3. Pacing & cutting
- **Average shot length 0.5–0.8 s.** Cut on every beat or every other beat of the track. Nothing runs longer than ~1.5 s except the hook or the final shot (up to 2 s).
- **Hard cuts only.** No dissolves, no wipes, no zoom transitions.
- Cut **on motion**: whip pans, a hand passing the lens, a door opening, a car passing. Let the motion carry into the next clip.
- Alternate wide → close → POV to keep the rhythm varied. Avoid two similar framings back to back.
- Ramp speed slightly (100% → 60–70%) on 2–3 hero moments, like the cheers or a car door opening, then snap back.
- Keep natural handheld and gimbal movement. Don't over-stabilize. A slight wide-lens distortion (GoPro / iPhone 0.5×) is part of the look.

### 4. Audio
- One upbeat track (hip-hop, afro/amapiano, or a melodic house edit, 100–125 BPM). Start at the drop or the hook of the song, not the intro.
- Duck the music −8 dB under any short natural-sound moments I want to keep (laughter, a glass clink, an engine rev, a snow crunch). Use 2–4 of them max.
- Fade out the last 0.5 s into the end card.

### 5. Color grade — "muted luxury film" look
Target feel: **desaturated, soft-contrast, slightly faded, cool shadows with warm skin**. Expensive and calm, not punchy or "Instagram-filter".

Node / step order (DaVinci Resolve terms; Premiere Lumetri / CapCut equivalents in brackets):

1. **Normalize:** convert log/HDR to Rec.709, set white balance per clip, and match exposure across shots first.
2. **Contrast:** lower overall contrast ~8–10%. **Lift the blacks** so true black sits at about **6–9% (≈ 15–23 on 0–255)**. Nothing should be crushed to pure black. **Roll off the highlights** so whites peak around **90–93%**. No clipped specular whites, and snow should read as soft grey-white rather than blown out. [Lumetri: Contrast −15, Highlights −25, Whites −15, Blacks +20, Faded Film 15–25]
3. **Saturation:** global saturation **−15 to −20%**. Pull back saturated greens and bright oranges/yellows a bit more (−25%) so supercars and neon don't scream. Keep skin at normal saturation. [HSL: Green sat −30, Yellow sat −20]
4. **Split tone:**
   - Shadows → cool **teal/blue-grey** (slight; on a 0–255 scale shadows should sit around R38 G32 B37, faintly cool and lifted).
   - Mids/skin → **warm amber/peach** (indoors, mids land around R150 G122 B100).
   - Highlights → neutral to slightly warm cream. Never pure white.
   [Lumetri Color Wheels: Shadows toward teal, small amount; Highlights toward warm, small amount]
5. **Scene-specific:**
   - *Snow/daylight exteriors:* lean cool and blue-grey, keep the snow slightly underexposed and grey, and don't let skies go cyan.
   - *Interiors/night:* let the practical lights (bulbs, candles) glow warm amber and keep the shadows deep but lifted. Add a teal accent from ambient light where it exists.
   - *Supercars/sunny locations:* slightly warmer, still desaturated.
6. **Skin protection:** qualify skin tones and keep them natural and warm on every skin tone. Don't let the cool shadow tint muddy darker skin. Add a touch of luminance to faces.
7. **Texture / finishing:**
   - Fine **film grain**: 35mm, low intensity (~10–15%).
   - Soft **vignette**: ~15–20%, feathered wide.
   - Subtle **halation/bloom** on practical lights and highlights (Glow at ~10%).
   - Optional: soften with ~5–10% Mist / Black Pro-Mist diffusion.
8. **Consistency:** shot-match every clip so the whole reel feels like one roll of film. Average luma should land around **~32% (≈ 80–85 / 255)**, so the reel overall reads moody and a bit dark.

Quick ffmpeg approximation, useful as a starting point or a batch preview (tested):

```bash
ffmpeg -i input.mp4 -vf "eq=contrast=0.92:brightness=-0.03:saturation=0.82,\
curves=r='0/0.06 0.5/0.50 1/0.93':g='0/0.07 0.5/0.48 1/0.92':b='0/0.10 0.5/0.46 1/0.90',\
colorbalance=bs=0.04:bm=-0.02:rh=0.03:gh=0.01,vignette=PI/5,noise=alls=6:allf=t" \
-c:v libx264 -crf 17 -preset slow -c:a copy output.mp4
```

### 6. Text & overlays
- Only **one** title (the hook) plus optional small location tags (`OSLO, NORWAY` / `SANTORINI`) in a thin, widely tracked sans at 60% opacity, lower third, on screen 1 s.
- No subtitles, emojis, stickers, or busy captions.
- Keep the top 10% and bottom 20% of the vertical frame clear for platform UI.

### 7. What to avoid
- Over-saturated, high-contrast, or HDR-looking images. Orange-and-teal pushed too far. Crushed pure blacks. Blown-out snow or skies.
- Slow pacing, long establishing shots, crossfades, or flashy transition packs.
- Shots that are too steady or static for the energy (unless it's the hook or the outro).

### 8. Deliverables
1. Final reel (9:16) with the grade applied.
2. A clean, ungraded version and the LUT/.cube or preset used, so I can reuse the look.
3. A short shot list with timestamps, showing what was used where.

---

## Analysis notes (from the reference videos)

| Metric | Ref A (ski trip, 768×576) | Ref B (lux lifestyle, 1024×576) |
|---|---|---|
| Content length (excl. end card) | ~27 s | ~15 s |
| Cuts detected | 37 | 20 |
| Avg shot length | ~0.65 s | ~0.7 s |
| Avg luma (0–255) | 84 | 80 |
| Black floor (avg low) | 36 (lifted) | 38 (lifted) |
| Highlight ceiling (avg high) | 143 | 128 (rolled off) |
| Avg saturation (signalstats) | 7.2 (very low) | 7.5 (very low) |
| Chroma bias | slightly blue (U 129) | slightly blue (U 128.5) |
| Shadow RGB (sample) | 39 / 33 / 36 | 39 / 29 / 23 (warm interior) |
| Mid RGB (sample) | 146 / 124 / 113 | 158 / 122 / 91 |

Both end on an identical ~4–6 s TikTok handle end card on a dark navy background.
