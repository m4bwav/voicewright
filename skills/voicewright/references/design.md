# Designing a voice

Prompts move delivery more than identity. Trait prompts are a way to get different candidates, not a proven way to get a better one: in a blind listen (2026-11-04, Qwen3, four briefs, one take each, one listener) traits sounded less stock on the maid and villain, the plain brief on the dwarf and the young woman. So render both and let the ear choose. Short labels can still land on an engine's defaults: in a 2026 study, adjective-only prompts to one hosted engine were heard as 93% white, 86.6% male and 60% US (figures from a search summary; treat as indicative). The sheet records what the chosen voice does acoustically, whichever prompt found it.

## The sheet

Required: `age`, `pitch` (a band in words, then measured Hz once rendered), `resonance` (chest, mouth, nasal, head), `texture` (breathy, creaky, hoarse, smooth), `pace`, `pitch_movement`, `attitude`. Optional: `accent`, `quirks`, `breath`, `rhythm` (a repeated emphasis pattern, separate from `pace`; direct it per line, since a prompt may not hold it), `key_line` (one short natural phrase rendered first when checking this voice), `not` (what to avoid).

Optional conversational style, kept apart from timbre: `turn_gap` (latch, short, long: how soon this speaker comes in after another), `overlap` (cooperative, takeover, none: talking along to support, or cutting in to take the turn), `silence` (fills, waits), `irony` (contour, deadpan: whether a joke is marked in the melody or played flat). Style is not accent: never turn it into ethnic or regional costume. These dials come from a book on conversational style (Tannen); book rule, unverified on engines.

Two more optional axes, from a singing-teaching book (Sadolin): `energy` (gentle or sharp: a soft speaker who tires when pushed loud, or a bright, loud one who cracks when asked to go quiet) and `colour` (light to dark). Darker tends to read as weight and authority, lighter as youth or tenderness. Book rule, unverified on engines.

A cloned voice keeps its quirks: a small hitch, an odd vowel, its own pitch. Smoothing them away or shifting the pitch can make it someone else, so change them only when asked.

Before picking traits, write five facts about the speaker (age and body, temperament, work, social place, beliefs) and let the traits follow; they stay notes, not sheet fields (Linklater, section 37; unverified on engines).

## Turning a type into traits

| brief | default trap | ask instead |
|---|---|---|
| gruff old dwarf | constant growl, pantomime | chesty, breath runs out at phrase ends, slow bursts, dry patience |
| sassy maid | squeaky, flirty, a class or race caricature | mid-low, tired and level, precise, bored competence |
| sweet young woman | bright, breathy, smiling | whatever the character is: low, dry, long pauses |
| evil villain | deep, slow, hissing | high, gentle, polite, hesitant |

Contrast against the type where the story allows it. Keep the type word out of trait prompts. A plain-brief candidate may use it, unless the brief itself is a caricature of a class, race or gender: then skip that candidate.

## Accent and identity

An accent is part of who someone is, not a colour. Use one only when the character has a reason, keep it within what the engine does credibly, and have someone from that place hear it if it ships. Labels such as "foreign" and "exotic" give inconsistent and unkind results. Language or dialect labels often do not match what listeners hear (FAccT 2025).

## Widening the range when candidates collapse

When two voices sit close, change several of pitch, texture, pace, rhythm and resonance at once, then prove it with `VW cast` (acting craft, untested on engines). In order of cost: different traits (if every prompt gives the same speaker, change engine first: Qwen3 VoiceDesign collapsed young female mezzo prompts, VoxCPM2 did not); a different seed (works only on engines with no fixed speaker); a different reference with unusual material you have rights to; speaker-embedding blending where the engine exposes it; voice conversion over a base performance. Blends far from training data hold less steadily. Formant and pitch moves over about 2 semitones start to sound processed: listen.

On VoxCPM2 the seed picks the speaker more than the words do. Measured 2027-01-01, 17 descriptions of mature women by 3 seeds, CAM++ cosine: same seed with another description, median 0.41 and 25% at 0.55 or over; same description with another seed, 0.26 and 4%; neither shared, 0.20 and 1%. So a new voice for the cast gets a new seed as well as a new description, and every description is tried on several seeds (L-018).

A pitch word is a wish. "Deep contralto" came out at 244, 157 and 152 Hz on three seeds, and "low velvety voice" at 277, 176 and 179. Measure each take and choose by the number, then by ear. Low is not rough: compare the harmonics-to-noise ratio and shimmer of candidates (Praat, through parselmouth) and listen first to the ones that are low and clean. Six of the 51 takes came out at 100 to 134 Hz, where men usually speak: check that a low take still sounds like the person described.

Alike voices also separate by style: turn gap, rate, pitch range and loudness. Give speakers in a scene different tempos so it does not run at one pace (book rule, unverified).

## Proving it

Blind, level-matched, same line, with a plain-brief candidate in the set. Agent opinion does not count. Measurements only show the voices differ. Do not claim traits beat briefs: so far they tie, 2 to 2.
