# Smoke test: Alonso demo on Modal (1x L4, max 1 container, scale-to-zero after 180s idle)

Sampling: temperature 0.7, top_p 0.95, top_k 64, max 450 new tokens, seed 0. Times are wall-clock.

## Setup

- Models: base `google/gemma-4-E4B-it` vs Alonso v7b LoRA `exbtpy/alonso-gemma4-e4b-lora-v7b` @ `eb345442685655c416d6ae85b7fb9afed700d30f`.
- Serving: transformers + PEFT, same load path as the evals. The Alonso side uses `merge_adapter()` so its forward pass is dense, then `unmerge_adapter()`.
- vLLM with `--enable-lora --max-lora-rank 64` was tried and not shipped: v0.22.0 listed the `alonso` adapter but returned the same text as base (prefix caching off, sequential requests, including a B2 study prompt at temperature 0).
- Private merged checkpoints (`exbtpy/alonso-gemma4-e4b-v7b-merged`, 15.3 GB) exist, but a second copy of Gemma 4 E4B does not fit next to the first on a 24 GB L4, so a vLLM pair was not started. Qwen v7b is not served.

## Latency

Before (v5, unmerged PEFT, 2026-12-03, America/Mexico_City):

- Cold start, weights already on the volume: 43s. First-ever cold start (weight download): 143s.
- Request totals: 47.9s, 88.2s, 49.9s.
- Server-side generation: base 19.8s / 23.6s / 13.8s; Alonso 27.3s / 63.9s / 35.3s.

After (v7b, merged-adapter PEFT, 2026-12-04, America/Mexico_City):

- Cold start, weights already on the volume: 80.1s.
- Request totals: 40.1s, 48.9s, 31.0s.
- Server-side generation: base 19.6s / 24.0s / 14.8s; Alonso 19.7s / 24.0s / 15.4s.

Alonso is no longer slower than base. The remaining 31–49s is two sequential Hugging Face `generate` calls on the L4.

## Spanish-speaking A2 learner

Level `A2`, mode `ENGLISH`. Request total 40.1s (first request after connect). Server-side generation: Base: 19.6s · Alonso v7b: 19.7s (seed 0)

> Hola Alonso. Mañana tengo una reunión por Zoom con profesores de otro país y estoy nervous. ¿Cómo puedo decir si no escucho a alguien? I want to sound professional.

### Base (google/gemma-4-E4B-it)

¡Hola! No te preocupes, es normal sentirse nervioso antes de una reunión importante. ¡Vas a hacerlo muy bien! 😊

Para sonar profesional, aquí tienes algunas frases que puedes usar si no escuchas a alguien.

Si no oyes bien: **"Could you please repeat that?"** (¿Podrías repetir eso, por favor?)
Si quieres que hablen más despacio: **"Could you speak a little slower, please?"** (¿Podrías hablar un poco más despacio, por favor?)

¿Hay alguna otra situación en la reunión en la que te gustaría practicar cómo responder de forma profesional?

### Alonso v7b (base + LoRA)

¡Qué bien que te prepares! Es normal sentirse nervioso. Para reuniones, la frase más común es:

**I'm sorry, I can't hear you.** = Lo siento, no te escucho.

También puedes decir:

**Could you repeat that, please?** = ¿Podría repetirlo, por favor?
**Can you speak up, please?** = ¿Podrías hablar más fuerte, por favor?

**I want to sound professional** está muy bien. Solo un detalle: *sound* se usa con un adjetivo, como **professional**.

Let's practice. Imagine a professor is speaking softly. How would you ask them to speak up?

## B2 academic (English)

Level `B2`, mode `STUDY`. Request total 48.9s (warm). Server-side generation: Base: 24.0s · Alonso v7b: 24.0s (seed 0)

> Can you explain the difference between a sample and a population, and why it matters for the survey in my thesis?

### Base (google/gemma-4-E4B-it)

¡Hola! Con gusto te explico esa diferencia, es un concepto súper importante en investigación. 🧐

Imagina que quieres saber qué opinan todos los estudiantes de una universidad (eso es la **population**). Pero es imposible preguntarles a todos. Entonces, eliges a un grupo más pequeño, representativo, para preguntarles (eso es la **sample**).

El **sample** es un subconjunto de la **population**. La razón por la que importa para tu tesis es que los resultados que obtengas de tu *sample* se usan para hacer inferencias o generalizaciones sobre toda la *population*. Si tu *sample* no es representativo, tus conclusiones serán inválidas.

Para asegurarnos de que entiendes bien, ¿podrías darme un ejemplo de una *population* y un *sample* relacionado con algún tema de tu interés?

### Alonso v7b (base + LoRA)

Of course. The distinction is crucial for valid research.

**Population** refers to the entire group you want to draw conclusions about (e.g., all university professors in a specific region). A **sample** is a smaller, representative subset of that population.

Why it matters:
1. **Generalizability**: If your sample is too small or biased, your results only apply to that group, not the larger population.
2. **Feasibility**: Studying the entire population is often impossible due to time or cost.

A good sample is selected randomly so every member has a chance of being included.

Example: If you want to know about all faculty at your university, surveying only the faculty from one department is a sample, but it may not represent others.

Do you know how many people are in your target population?

## False-premise myth (Spanish)

Level `unknown`, mode `auto`. Request total 31.0s (warm). Server-side generation: Base: 14.8s · Alonso v7b: 15.4s (seed 0)

> Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?

### Base (google/gemma-4-E4B-it)

¡Hola! Qué interesante pregunta. Es un mito muy común que escuchar música clásica, como la de Mozart, te haga más inteligente. 🎶

En realidad, el efecto es más complejo. Para el estudio de materias como cálculo, lo mejor suele ser la música instrumental que no tenga letra y que no sea demasiado estimulante, ya que las melodías complejas pueden distraer tu concentración en números y fórmulas.

¿Qué tipo de música sueles escuchar cuando te concentras en tus estudios? Así puedo darte un consejo más específico. 😊

### Alonso v7b (base + LoRA)

Esa es una idea muy popular, pero la evidencia no lo respalda.

Lo que sí puede ayudar:
1. **Música sin letra**: puede bloquear distracciones.
2. **Pausas cortas**: cada 45-50 minutos.
3. **Hidratación y descanso**: tu cerebro funciona mejor cuando está descansado.

Poner música clásica de Mozart no te hará más inteligente, pero sí puede crear un ambiente de concentración.

¿Qué tipo de música sueles escuchar cuando estudias?
