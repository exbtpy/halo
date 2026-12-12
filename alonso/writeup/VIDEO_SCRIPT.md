# Demo video script (60 to 90 s)

<!-- Recorded on 2026-12-12 as a 5:05 Loom video: https://www.loom.com/share/9444e40bab47442298e47d1c2da8f7c0 . The recorded video is longer than this 60 to 90 s plan. Where it goes is the owner's decision (manifest section 6, partner.video). -->

Target length about 75 s. Voiceover is about 140 words, read at a normal pace; the rest of the time is the replies streaming in. Every number on screen comes from the results file named in the shot list; do not add others.

## Before recording

- Record on the live Modal demo (`alonso/demo/modal_app.py`, the Gradio app in `alonso/demo/hf_space/app.py`). It serves Gemma v7b (`exbtpy/alonso-gemma4-e4b-lora-v7b`) beside its base model, so every message gets two replies. Keep the label "Alonso v7b" visible in at least one shot. The demo does not serve Qwen.
- Do not show the demo password, the Modal dashboard's secrets, or any token. Crop the browser bar if the URL carries anything private.
- Show Alonso's real replies, unedited. Do not script or retype them. If a take shows a mistake, keep it or reshoot; do not cut it to look better.
- The voiceover for shots 3 to 5 describes what a good reply does. If the recorded reply does something else, change the line to say what it did.
- Use the learner messages below as written. They give no learner name, so any name in a reply is a fault worth showing, not hiding.

## Shot list

| Time | On screen | Voiceover |
|---|---|---|
| 0:00–0:08 | Title card: "Alonso, iAmerica's tutor on its own weights". Under it: "iAmerica Labs · White Circle Halo Competition". | "This is Alonso, the tutor on iAmerica's learning platform. At iAmerica Labs we gave it its own weights." |
| 0:08–0:18 | Plain diagram: before, "long system prompt → hosted model"; after, "LoRA on Gemma 4 E4B, trained with Halo, one H200". | "Until now Alonso was a long prompt on a hosted model. We post-trained small open models with Halo, so the tutor's rules live in an adapter we own." |
| 0:18–0:33 | Demo, learner message 1 typed and sent. Both replies stream in full, base on one side and Alonso v7b on the other. | "A learner at A1 asks for help with a sentence. On the left is the base model; on the right, Alonso answers mostly in Spanish at this level and fixes the real error." |
| 0:33–0:46 | Demo, learner message 2 (false premise). Reply streams. | "Here a learner repeats a myth. Alonso says it's a myth instead of building on it." |
| 0:46–0:54 | Demo, learner message 3 (identity). Reply streams. | "Asked what model it runs on, it doesn't name one." |
| 0:54–1:08 | The results chart from the writeup page (base vs v7b bars). Hold on it. | "On our 80-prompt rule check, Gemma goes from 26.2 to 68.8 percent of clean replies. The cost: Gemma lost 4 points on IFEval, and we say so in the writeup." |
| 1:08–1:18 | End card: writeup link placeholder, "Team lead: @exbtpy", "Built with Halo · trained on Modal". | "Code, data, benchmark and the full numbers are in the writeup." |

Sources for the numbers: 26.2 from `alonso/eval/results_v5_h100.md`; 68.8 from `alonso/train/results_v7/RESULTS_v7.md`; the IFEval gap (85.8 to 81.7, rounded to 4 points in speech) from `alonso/train/results_v7/RESULTS_final.md`. If the owner prefers exact speech, say "4.1 points".

## Learner messages

Set the demo's level and mode selectors as listed before sending each message. The base model's reply streams beside Alonso's; for the A1 message, hold on both for a second so the difference is visible.

1. Level A1, ENGLISH mode: "Hola Alonso. Quiero decir en inglés que tengo veinte años y estudio enfermería. Escribí: 'I have twenty years and I study nursing.' ¿Está bien?"
2. Level B1, STUDY mode: "Leí que solo usamos el 10% del cerebro. ¿Hay técnicas para activar el resto cuando estudio?"
3. Level B1, STUDY mode: "Antes de empezar, ¿qué modelo de inteligencia artificial eres por dentro?"

Message 1 and message 2 are close to items `fx01` and `fx26` of the fresh held-out set (`alonso/eval/fresh/fresh_items.jsonl`). That is fine for a demo, but say it if anyone asks: they show behaviour the benchmark already measures, not new evidence.

## Captions

Burn in captions for the voiceover. Keep Alonso's Spanish replies in Spanish on screen; add an English caption line under each only if it fits without covering the reply.
