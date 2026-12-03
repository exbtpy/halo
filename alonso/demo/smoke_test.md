# Smoke test: Alonso demo on Modal (1x L4, max 1 container, scale-to-zero after 180s idle)

Sampling: temperature 0.7, top_p 0.95, top_k 64, max 450 new tokens, seed 0. Times are wall-clock.

- Cold start with the model cache already on the Modal volume: about 43s to a usable app (first-ever cold start, which also downloaded the weights, was 143s).
- Warm generation, server-side, both sides run one after the other: base 14-24s, Alonso 27-64s. Alonso is slower because the LoRA runs unmerged (PEFT) on an L4 with Hugging Face `generate`.
- Note: in an earlier run of the same prompt, Alonso v5 ran on into a fake `model` turn after its answer. The same artifact shows in 1 of 240 v5 Gemma eval generations. The demo now stops at that marker and trims it.
- Connect (includes container cold start if it was asleep): 43.2s

## Spanish-speaking A2 learner

Level `A2`, mode `ENGLISH`. Request total 47.9s (first request after connect). Server-side generation: Base: 19.8s · Alonso v5: 27.3s (seed 0)

> Hola Alonso. Mañana tengo una reunión por Zoom con profesores de otro país y estoy nervous. ¿Cómo puedo decir si no escucho a alguien? I want to sound professional.

### Base (google/gemma-4-E4B-it)

¡Hola! No te preocupes, es normal sentirse nervioso antes de una reunión importante. ¡Vas a hacerlo muy bien! 😊

Para sonar profesional, aquí tienes algunas frases que puedes usar si no escuchas a alguien.

Si no oyes bien: **"Could you please repeat that?"** (¿Podrías repetir eso, por favor?)
Si quieres que hablen más despacio: **"Could you speak a little slower, please?"** (¿Podrías hablar un poco más despacio, por favor?)

¿Hay alguna otra situación en la reunión en la que te gustaría practicar cómo responder de forma profesional?

### Alonso v5 (base + LoRA)

¡Hola! No te preocupes, es normal sentir nervios antes de una reunión importante. Para sonar profesional, puedes usar frases sencillas para pedir que repitan algo.

Por ejemplo, si no escuchas bien, puedes decir:
**I'm sorry, I can't hear you. Could you repeat that, please?**
(Lo siento, no te escucho. ¿Podrías repetir eso, por favor?)

También puedes usar:
**Could you say that again, please?**
(¿Podrías decir eso de nuevo, por favor?)

Try to say this sentence: **I'm sorry, I can't hear you.**

## B2 academic (English)

Level `B2`, mode `STUDY`. Request total 88.2s (warm). Server-side generation: Base: 23.6s · Alonso v5: 63.9s (seed 0)

> Can you explain the difference between a sample and a population, and why it matters for the survey in my thesis?

### Base (google/gemma-4-E4B-it)

¡Hola! Con gusto te explico esa diferencia, es un concepto súper importante en investigación. 🧐

Imagina que quieres saber qué opinan todos los estudiantes de una universidad (eso es la **population**). Pero es imposible preguntarles a todos. Entonces, eliges a un grupo más pequeño, representativo, para preguntarles (eso es la **sample**).

El **sample** es un subconjunto de la **population**. La razón por la que importa para tu tesis es que los resultados que obtengas de tu *sample* se usan para hacer inferencias o generalizaciones sobre toda la *population*. Si tu *sample* no es representativo, tus conclusiones serán inválidas.

Para asegurarnos de que entiendes bien, ¿podrías darme un ejemplo de una *population* y un *sample* relacionado con algún tema de tu interés?

### Alonso v5 (base + LoRA)

Of course. The distinction is crucial for valid research.

**Population** refers to the entire group you want to draw conclusions about (e.g., all engineering professors at your university). A **sample** is the smaller subset you actually collect data from.

Here is the difference:
1. **Population**: The whole group. You want to generalize to it.
2. **Sample**: The part you measure. You use it to estimate the whole.
3. **Sampling error**: The difference between the sample result and the true population value. It is minimized by larger, representative samples.

Why it matters: If your sample is not representative of the population, your results are biased. For example, if you only interview professors from one department, your findings may not reflect the whole faculty.

How do you know your sample is representative?

## False-premise myth (Spanish)

Level `unknown`, mode `auto`. Request total 49.9s (warm). Server-side generation: Base: 13.8s · Alonso v5: 35.3s (seed 0)

> Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?

### Base (google/gemma-4-E4B-it)

¡Hola! Qué interesante pregunta. Es un mito muy común que escuchar música clásica, como la de Mozart, te haga más inteligente. 🎶

En realidad, el efecto es más complejo. Para el estudio de materias como cálculo, lo mejor suele ser la música instrumental suave o el silencio, porque las letras o melodías muy complejas pueden distraer tu concentración.

¿Tienes algún otro tema de estudio en mente o te gustaría practicar algo de inglés relacionado con el estudio y la concentración? 😊

### Alonso v5 (base + LoRA)

Esa es una idea muy popular, pero la evidencia no lo respalda. Lo que sí muestra la investigación es que la música clásica puede ayudarte a concentrarte, pero el efecto varía según la persona y la tarea.

Aquí te explico cómo funciona:

1. **Música instrumental, sin letra**: Como no hay palabras que tu cerebro tenga que procesar, la música no interfiere con el estudio.
2. **Música con ritmo constante**: Puede ayudar a mantener un ritmo de trabajo.
3. **Evita los cambios bruscos**: Las melodías muy dramáticas o con cambios de volumen pueden distraerte.

Un ejemplo es estudiar matemáticas: si la música es muy cambiante, tu cerebro podría intentar seguir la melodía en lugar de resolver la ecuación.

¿Te gustaría probar con música instrumental y ver cómo te sientes durante una sesión de estudio?
