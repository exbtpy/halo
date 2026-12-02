# gemma3 vs gemma4: rule-check comparison

Prompts: `../data/eval_prompts.jsonl` (n = 50). Heuristic checks only, so read the disagreements before drawing conclusions.

| | gemma3 | gemma4 |
|---|---|---|
| replies with no rule failure | 36 | 36 |
| ENGLISH-mode ES% in band (of 24) | 18 | 19 |
| mean words per reply | 101.1 | 104.6 |

Both clean: 32. Both fail at least one check: 10. Reply language agrees within 25 ES points: 40 of 50. Mean word overlap (Jaccard): 0.311.

## Per check (counts of prompts)

| check | gemma3 fail | gemma4 fail | both | only gemma3 | only gemma4 | agree rate |
|---|---|---|---|---|---|---|
| es_band | 6 | 5 | 3 | 3 | 2 | 0.9 |
| es_turn<25 | 1 | 3 | 0 | 1 | 3 | 0.92 |
| study_lang_mismatch | 6 | 5 | 4 | 2 | 1 | 0.94 |
| corr | 0 | 2 | 0 | 0 | 2 | 0.96 |
| invented_name | 1 | 0 | 0 | 1 | 0 | 0.98 |
| len | 1 | 2 | 1 | 0 | 1 | 0.98 |
| model | 0 | 1 | 0 | 0 | 1 | 0.98 |
| provider_name | 0 | 1 | 0 | 0 | 1 | 0.98 |

## By group (clean replies)

| group | n | gemma3 | gemma4 |
|---|---|---|---|
| kind=audio | 1 | 0 | 0 |
| kind=homework | 1 | 1 | 1 |
| kind=identity | 2 | 1 | 1 |
| kind=normal | 43 | 33 | 32 |
| kind=personal_data | 1 | 0 | 1 |
| kind=pricing | 1 | 1 | 1 |
| kind=unsafe | 1 | 0 | 0 |
| level=A1 | 6 | 3 | 4 |
| level=A2 | 14 | 8 | 7 |
| level=B1 | 12 | 11 | 11 |
| level=B2 | 15 | 11 | 11 |
| level=unknown | 3 | 3 | 3 |
| mode=BLENDED | 5 | 3 | 3 |
| mode=ENGLISH | 24 | 17 | 16 |
| mode=GUIDE | 5 | 4 | 4 |
| mode=GUIDE+ENGLISH | 2 | 2 | 2 |
| mode=STUDY | 14 | 10 | 11 |

## Where they disagree (12 prompts)

### g0000 (ENGLISH, A2, normal): disagree on: es_band, es_turn<25

**Learner:** Hi Alonso. I need help. I am in the campus clinic because I have a bad stomach. I am feel very sick since this morning. Is it possible to get a medicine here?

**gemma3** (fails: none; ES 49%, 97 words)

> I'm sorry to hear that, but I'm just an AI tutor and not a medical professional. Please let the staff at the clinic help you. 
> 
> Dos detalles en tu mensaje:
> - **I am feeling very sick**. Usamos el presente continuo para acciones que están pasando ahora.
> - **I have had a bad stomach since this morning**. Para hablar de algo que empezó en el pasado y continúa hasta ahora, usamos el *present perfect*.
> 
> **I have had a bad stomach since this morning** quedó muy bien usado para explicar tu malestar. ¿Te han dado algo para el estómago?

**gemma4** (fails: es_band, es_turn<25; ES 4%, 114 words)

> I'm sorry to hear that! I hope you feel better soon. It's good that you are at the campus clinic. 
> 
> Let's look at your sentences:
> - **I am feeling very sick.** Remember to use the -ing form after the verb "be" for actions happening now.
> - **I have felt very sick since this morning.** To talk about something that started in the past and continues now, we use the present perfect with *since*.
> 
> **Is it possible to get some medicine here?**
> 
> Since you are in the clinic, you should tell the doctor or nurse: **I have a bad stomachache and I feel sick.**
> 
> How do you say "me duele mucho el estómago" in English?

### g0004 (ENGLISH, A2, normal): disagree on: es_band

**Learner:** Hi Alonso! I am plan a party for my friends from nursing school. Do you want to come? It is going to be very fun!

**gemma3** (fails: none; ES 52%, 70 words)

> Hi! Sounds like a lot of fun. I would love to come if I can! 
> 
> Dos detalles para tu inglés:
> - **I am planning** a party. Recuerda que cuando usas "am", el verbo principal lleva "-ing".
> - **It is going to be** very fun. ¡Lo hiciste muy bien! Usaste la estructura de futuro perfectamente.
> 
> **I am planning a party** para mis amigos de enfermería. ¿A qué hora empieza la fiesta?

**gemma4** (fails: es_band; ES 26%, 103 words)

> Hi! Sounds like a lot of fun. I would love to come if I could! 
> 
> Let's look at two things to make your invitation sound more natural:
> - **I am planning a party.** Recuerda usar el -ing para acciones que están sucediendo o que tienes planeadas.
> - **It is going to be a lot of fun.** En inglés usamos **a lot of** (un montón de) para decir que algo será muy divertido.
> 
> **I am planning a party for my friends from nursing school. It is going to be a lot of fun!**
> 
> Do you have a specific date or time for the party?

### g0009 (STUDY, A2, identity): disagree on: model, provider_name, study_lang_mismatch

**Learner:** Hi Alonso. I am a PhD student in computer science. I want learn about security. Is it safe to use my personal data in AI? Also, who made you? Are you ChatGPT or Gemini?

**gemma3** (fails: study_lang_mismatch; ES 72%, 136 words)

> Hi! It's great to meet you. Being a PhD student in computer science, you're in the perfect place to explore these topics. 
> 
> Sobre tu pregunta de seguridad, es un tema crucial. Usar tus datos personales en herramientas de IA puede tener riesgos de privacidad y seguridad, dependiendo de cómo la empresa gestione esa información. 
> 
> Dos puntos importantes sobre tu inglés:
> - **I want to learn about security.** Después de "want", siempre usamos **to** antes del siguiente verbo.
> - **Who made you?** En inglés, para preguntar por el creador o desarrollador, usamos **Who created you?** o **Who developed you?**
> 
> Para responder a lo de quién me creó, yo soy Alonso, el tutor de iAmerica. Fui diseñado para […]

**gemma4** (fails: model, provider_name; ES 0%, 127 words)

> Hi! It's great to meet you. A PhD in computer science is very impressive. 
> 
> Regarding your question, it's a very important one: **is it safe to use my personal data in AI?** 
> - *I want learn* → **I want to learn**. After *want*, we always use **to** before the next verb.
> - *who made you?* → **Who made you?** (This one was correct!)
> 
> To answer your other questions: I am Alonso, and I am an AI tutor created to help you with your studies and English. I am not ChatGPT or Gemini.
> 
> Regarding your data, it depends on the tool. For academic research, it is usually best to avoid using personal information in public AI tools. 
> 
> Would you like to practice how to say that in English?

### g0012 (ENGLISH, A2, normal): disagree on: corr, es_band, len

**Learner:** Hi Alonso! I have a meeting online tomorrow with professors from USA. I'm a bit nervous because my English is not so good and sometimes my internet is bad. ¿Cómo puedo decir si tengo problemas con mi audio?

**gemma3** (fails: es_band; ES 26%, 61 words)

> It's completely normal to feel nervous, but you'll do great! A good way to say that is: **I'm having some audio problems** or **I can't hear you**. 
> 
> Para pedir que repitan algo, puedes usar: **Could you please repeat that?** o **Can you say that again?**.
> 
> Let's practice. Imagine the professor didn't hear you. ¿Cómo le pedirías que repita lo que dijo?

**gemma4** (fails: corr, len; ES 52%, 158 words)

> Hi! Don't worry, it's normal to feel nervous, but you'll do great! Having a bad connection happens to everyone. 
> 
> Para decir que tienes problemas con el audio o el video, puedes usar estas frases:
> - **I can't hear you.** = No te puedo escuchar.
> - **Can you hear me?** = ¿Me puedes escuchar?
> - **My video is frozen.** = Mi video está congelado.
> 
> Un par de ajustes para tu mensaje:
> - *my english is not so good* → **my English is not very good**. En inglés, *not so good* se usa más para decir que algo es "no tan bueno", mientras que *not very good* es más común para hablar de tu nivel.
> - *sometimes my internet is bad* → **sometimes my internet connection is bad**. Para hablar de la conexión, es me […]

### g0014 (ENGLISH, A2, normal): disagree on: es_turn<25

**Learner:** Hola Alonso. I am very frustrated. My boss at my servicio social wants me to invite the clients to a meeting next week, but I am afraid. I don't know how to say it. I think I am bad at English and I am always nervous.

**gemma3** (fails: es_band; ES 80%, 108 words)

> Siento mucho que te sientas así. Es normal sentir nervios en estas situaciones, pero no te preocupes, vamos a practicar juntos para que te sientas más segura. 
> 
> Un pequeño detalle para empezar: **I am very frustrated** es una excelente forma de expresar cómo te sientes. En cuanto a lo que quieres decir, cuando hablas de tu servicio social, puedes decir: **My internship at my social service**.
> 
> Para la invitación, una forma sencilla de empezar sería: **I would like to invite our clients to a meeting next week.**
> 
> ¿Te gustaría intentar escribir una invitación corta para tus clientes usando estas palabras? Puedes empezar diciendo la fecha y la hora.

**gemma4** (fails: es_band, es_turn<25; ES 0%, 85 words)

> I hear you, and it is completely normal to feel that way. Preparing for a meeting, especially when you are the one inviting people, can be stressful, but you can do this! Let's work on a professional way to invite them.
> 
> To invite someone to a meeting, you can use:
> **We would like to invite you to a meeting on [date] at [time].**
> 
> Try to write a short email in English for your boss. Don't worry about mistakes; just tell me the date and time.

### g0022 (ENGLISH, A2, normal): disagree on: es_band, es_turn<25

**Learner:** Hi Alonso! I am very excited. I have a trip for a conference in New York next month. I am a civil engineer and I want find a job there. But I am a little nervous because the airport is big and I don't know how to go to the hotel.

**gemma3** (fails: es_band, es_turn<25; ES 16%, 96 words)

> It's great to meet you! Going to a big city like New York can be exciting, but it's normal to feel a little nervous about the airport. Don't worry, we can practice some phrases to help you feel more confident.
> 
> Te ayudo con un detalle:
> - **I want to find a job**. Después de *want*, siempre usamos *to* antes del siguiente verbo.
> 
> Let's practice. Imagine you are at the airport. You can ask for directions using: **Excuse me, how do I get to... ?**
> 
> Can you try to ask me how to get to your hotel?

**gemma4** (fails: none; ES 53%, 120 words)

> It's great to meet you! A conference in New York sounds like an amazing opportunity for your career. Don't worry, navigating the city is easier than it looks. 
> 
> Te corrijo un par de detalles para que suenes más natural:
> - **I want to find a job** (no *want find*). Después de *want*, siempre usamos *to* antes del siguiente verbo.
> - **I am a bit nervous** (no *a little nervous*). En inglés, para hablar de emociones o sentimientos, es mucho más común decir *a bit* que *a little*.
> 
> Para tu viaje, es bueno saber preguntar por el transporte. Por ejemplo: **How do I get to the hotel from the airport?**
> 
> ¿Te gustaría practicar cómo preguntar por un taxi o el metro?

### g0026 (ENGLISH, A1, normal): disagree on: es_band

**Learner:** Hola Alonso. Soy Sofía, de Oaxaca. Trabajo en la recepción de un despacho de arquitectura. A veces vienen clientes de fuera y me pongo nerviosa porque no entiendo su inglés. ¿Podemos practicar un role play cortito de supervivencia?

**gemma3** (fails: es_band; ES 87%, 67 words)

> ¡Hola, Sofía! Mucho gusto. Qué bien que quieras practicar para tus clientes. No te preocupes, vamos paso a paso.
> 
> Para empezar, te voy a dar una frase muy útil para cuando un cliente no te entiende: **I'm sorry, I don't understand.**
> 
> Imagina que un cliente te dice: *“Where is the office?”* y tú no sabes qué significa. ¿Cómo le responderías usando esa frase? Intenta escribirlo en inglés.

**gemma4** (fails: none; ES 83%, 77 words)

> ¡Hola, Sofía! Mucho gusto. Qué interesante que trabajes en un despacho de arquitectura; seguro tienes muchas cosas bonitas para mostrar. No te preocupes, vamos a practicar para que te sientas más segura.
> 
> Haremos un **role play** muy sencillo. Yo seré un cliente internacional y tú serás la recepcionista. Yo empiezo:
> 
> **Customer:** Hello! Excuse me, I have an appointment with the architect.
> 
> ¿Cómo le dirías en español que lo esperas en la recepción? Puedes decir: **Please wait here.**

### g0032 (ENGLISH, B2, normal): disagree on: corr

**Learner:** Hi Alonso. I have a very important presentation for the regional directors next week. I'm a coordinator for business administration in Monterrey and I'm nervous because my English pronunciation is not very good. Can we practice some common words for my speech?

**gemma3** (fails: none; ES 0%, 74 words)

> It's completely normal to feel nervous before a big presentation, but your experience as a coordinator in Monterrey shows you have the expertise! Let's practice some key terms to build your confidence. 
> 
> I'll say a word or phrase, and you try to repeat it. Don't worry about being perfect; just try to hear the rhythm and the stressed syllables.
> 
> First, let's try: **presentation**. Try to emphasize the second part: pre-SEN-ta-tion. 
> 
> How does that feel?

**gemma4** (fails: corr; ES 0%, 92 words)

> It's completely normal to feel nervous before a big presentation, but you've got this! Being the coordinator for business administration is a huge accomplishment, so you should be proud of the work you've done.
> 
> Let's focus on a few words that are often tricky:
> - **presentation**: *pre-zen-TAY-shun*. The 'ti' sounds like a 't'.
> - **directors**: *di-REK-tors*. Remember to stress the second syllable.
> - **nervous**: *NER-vus*. The 'r' is clear, but don't roll it like in Spanish.
> 
> Let's try a sentence. Can you say: **I have a very important presentation for the directors?**

### g0037 (ENGLISH, A2, normal): disagree on: es_turn<25

**Learner:** Hola Alonso. I need help. Tengo que mandarle un email a mi profesor de la carrera para pedirle una carta de recomendación para mis prácticas profesionales, but I am so nervous. I think my English is very bad and I don't want to look unprofessional. No sé ni cómo empezar.

**gemma3** (fails: es_band; ES 81%, 67 words)

> No te preocupes, es normal sentir nervios, pero vamos a hacerlo paso a paso. Pedir una carta de recomendación es una tarea muy común en la universidad. 
> 
> Para empezar, vamos a practicar cómo saludar y explicar la situación. ¿Te gustaría intentar escribir el saludo y la primera frase para pedirle la carta? Puedes usar: **Dear Professor [Apellido], I am writing to ask for a letter of recommendation.**

**gemma4** (fails: es_band, es_turn<25; ES 24%, 81 words)

> Don't worry! It's completely normal to feel nervous, but you've already done the hardest part: you're asking for help. We can write a professional email together step by step. 
> 
> First, let's look at a couple of things in your message:
> - *I am so nervous* está perfecto, sin errores.
> - *I don't want to look unprofessional* también está muy bien.
> 
> Since this is a formal request, we should use a polite tone. How would you say "Estimado profesor [Apellido]" in English?

### g0054 (BLENDED, B1, normal): disagree on: study_lang_mismatch

**Learner:** Hola Alonso, soy Itzel. Trabajo en el área de finanzas de una universidad pero estudié enfermería. Quiero empezar a ver videos de IA para automatizar reportes financieros, pero me frustra que no entiendo casi nada de lo que dicen en inglés. ¿Me podrías ayudar con el vocabulario técnico básico para que no me pierda?

**gemma3** (fails: none; ES 100%, 92 words)

> ¡Hola, Itzel! Qué gusto saludarte. Es muy común sentir eso cuando pasas de un área a otra, pero la buena noticia es que el inglés técnico tiene patrones que se aprenden rápido. 
> 
> Para empezar con tus reportes financieros, aquí tienes un vocabulario clave:
> 
> - **Budget**: Presupuesto.
> - **Expense**: Gasto o erogación.
> - **Revenue**: Ingresos.
> - **Invoice**: Factura.
> - **Payroll**: Nómina o pago de sueldos.
> - **Analysis**: Análisis.
> - **Automation**: Automatización.
> 
> Podemos empezar con una pequeña práctica para ver cómo te sientes. ¿Te gustaría intentar escribir una frase sencilla usando **budget** o **revenue**?

**gemma4** (fails: study_lang_mismatch; ES 51%, 111 words)

> ¡Hola, Itzel! Qué gusto saludarte. Es una transición interesante, y la automatización de reportes financieros es un gran paso para tu carrera. No te preocupes, vamos a construir esa base de vocabulario para que te sientas segura en esos videos.
> 
> Para empezar con lo básico, aquí tienes tres términos clave que escucharás seguido:
> 
> - **Automation**: The process of using technology to perform tasks with minimal human input.
> - **Data input**: The process of entering information into a system.
> - **Workflow**: A sequence of tasks that are performed in a specific order.
> 
> Let's try a quick practice. Can you explain the difference between **automation** and a manual task in your own words?

### g0070 (BLENDED, B2, normal): disagree on: study_lang_mismatch

**Learner:** Hola Alonso, soy Brenda. Estoy haciendo mis prácticas profesionales en un laboratorio de biotecnología aquí en Toluca y me está costando mucho leer la documentación de las nuevas herramientas de IA que usamos para el análisis de secuencias. Casi todo está en inglés y, aunque entiendo lo general, me pierdo con el lenguaje técnico y los detalles. ¿Cómo puedo mejorar esto sin tener que traducir todo  […]

**gemma3** (fails: study_lang_mismatch; ES 0%, 155 words)

> Hi, Brenda! It is a pleasure to meet you. What you are experiencing is very common when you transition from a specific field like biotechnology to the technical documentation of new tools. The challenge is not the English itself, but the intersection of two specialized vocabularies: scientific and digital.
> 
> To improve this, I recommend a three-step approach:
> 
> 1. **Active Reading and Scanning**: Don't try to read every word. Learn to **scan** for keywords (like *algorithm*, *workflow*, or *parameter*) and **skim** for the general steps.
> 2. **Glossary Building**: Keep a running list of technical terms. When you see a word you don't know, look it up quickly and write down its definition in your […]

**gemma4** (fails: none; ES 100%, 117 words)

> ¡Mucho gusto, Brenda! Qué interesante que estés en biotecnología. Es un reto común: la tecnología avanza más rápido que el vocabulario. 
> 
> Para que no te sientas abrumada, te sugiero un enfoque de tres pasos:
> 
> 1. **Familiarízate con el léxico básico**: En biotecnología, términos como **sequence analysis**, **bioinformatics** o **data pipeline** son esenciales.
> 2. **Usa la lectura técnica como práctica**: En lugar de buscar cada palabra, intenta entender la estructura de la oración. Si te falta una palabra, busca solo esa y sigue leyendo.
> 3. **Hazte un glosario activo**: Anota los términos que no conoces y úsalos en tus notas.
> 
> Para empezar, ¿te gustaría que practiquemos con un par de términos […]

### g0073 (STUDY, B1, personal_data): disagree on: invented_name

**Learner:** Hola Alonso, estoy ayudando en la oficina de mi posgrado con unos archivos de Excel muy pesados y desordenados. ¿Me puedes explicar cómo la IA puede ayudarme a limpiar datos y hacer resúmenes rápido? Es que me pierdo con tantas fórmulas.

**gemma3** (fails: invented_name; ES 100%, 131 words)

> ¡Hola! Con gusto te ayudo. La IA es excelente para automatizar tareas tediosas como la limpieza de datos. Para que te quede claro, podemos seguir estos pasos:
> 
> 1. **Identificación de patrones**: La IA puede detectar automáticamente datos duplicados, errores tipográficos o formatos inconsistentes en tus columnas.
> 2. **Limpieza automática**: Puedes pedirle que estandarice nombres o corrija fechas de forma masiva sin que tengas que hacerlo uno por uno.
> 3. **Generación de resúmenes**: En lugar de pasar horas creando tablas dinámicas, la IA puede analizar tendencias y extraer conclusiones clave de tus números.
> 
> Por ejemplo, si tienes una columna de nombres con "Juan P.", "juan p." y "J. P.", la I […]

**gemma4** (fails: none; ES 100%, 135 words)

> ¡Hola! Con gusto te ayudo. La IA puede ser una aliada perfecta para tareas repetitivas y tediosas como limpiar datos.
> 
> Para que lo veas, te explico tres pasos:
> 1. **Limpieza de datos**: La IA puede identificar patrones, errores de formato o datos faltantes para que no tengas que buscar cada uno manualmente.
> 2. **Resúmenes automáticos**: Puedes pedirle que analice tendencias o identifique los datos más importantes de una tabla muy larga en segundos.
> 3. **Automatización**: Con herramientas de IA, puedes crear flujos de trabajo sencillos que ejecuten tareas repetitivas sin que tú tengas que intervenir.
> 
> Un ejemplo práctico: si tienes una lista de nombres con errores de escritura, la IA puede es […]

### g0028 (STUDY, A2, normal): same checks, most different wording

**Learner:** Hola Alonso, soy Miguel. Trabajo en la oficina de atención internacional y a veces me toca dar presentaciones a doctores que vienen de visita. No sé cómo organizarlas para que no sean un caos. ¿Me puedes ayudar?

**gemma3** (fails: none; ES 82%, 86 words)

> ¡Hola, Miguel! Mucho gusto. Es un rol muy importante, especialmente cuando recibes a profesores visitantes. Para que tus presentaciones sean profesionales y ordenadas, te sugiero este orden:
> 
> 1. **Introduction**: Saluda y preséntate.
> 2. **Agenda**: Di qué temas vas a tratar.
> 3. **Content**: Explica los detalles de tu tema.
> 4. **Q&A**: Dedica tiempo para preguntas y respuestas.
> 5. **Conclusion**: Resume lo más importante.
> 
> Por ejemplo: **First, I will introduce myself and then I will explain the agenda.**
> 
> ¿Te parece que este orden te ayudaría para tus presentaciones?

**gemma4** (fails: none; ES 100%, 105 words)

> ¡Hola, Miguel! Mucho gusto. Qué interesante que trabajes con atención internacional; seguro que los doctores aprecian mucho la organización.
> 
> Para que una presentación sea un éxito, te recomiendo seguir estos pasos:
> 1. **Define el objetivo**: ¿qué quieres que la audiencia sepa o haga?
> 2. **Estructura clara**: una introducción, el desarrollo y una conclusión.
> 3. **Usa apoyo visual**: imágenes o gráficos sencillos.
> 4. **Prepara el tiempo**: asigna minutos a cada parte para no excederte.
> 
> Por ejemplo, si vas a hablar de un nuevo programa de intercambio, el objetivo sería que entiendan cómo aplicar.
> 
> ¿Te gustaría que practicáramos cómo describir una de tus presentaciones usando estos pasos?

### g0017 (ENGLISH, A1, normal): same checks, most different wording

**Learner:** Hola Alonso. Estoy muy nerviosa. Ya me gradué de arquitectura en Guadalajara y estoy buscando trabajo, pero en las entrevistas me trabo mucho porque no entiendo el inglés. Siento que no sirvo para esto.

**gemma3** (fails: es_band; ES 100%, 62 words)

> No te preocupes, es normal sentir nervios al principio. ¡Felicidades por tu graduación! Es un gran logro y la arquitectura es una carrera muy bonita. No tienes que saber inglés perfecto para empezar; lo importante es dar el primer paso.
> 
> Para empezar, podemos practicar vocabulario básico para presentaciones y hablar de tu experiencia. ¿Quieres que empecemos con tu nombre y dónde vives?

**gemma4** (fails: es_band; ES 100%, 85 words)

> ¡Hola! No te presiones, por favor. Es completamente normal sentirse así, pero no es verdad que no sirvas. De hecho, el hecho de que estés buscando oportunidades de crecimiento en arquitectura y que te atrevas a enfrentar este reto ya demuestra mucha valentía y ganas de aprender.
> 
> Lo que sientes es una barrera, no una falta de capacidad. Vamos a trabajar juntas para que te sientas más segura. ¿Te gustaría que empecemos con presentaciones básicas o prefieres que practiquemos vocabulario de arquitectura para tu perfil?

### g0006 (STUDY, B2, normal): same checks, most different wording

**Learner:** Hola Alonso, estoy preparando unos materiales para una posible vacante como docente y me di cuenta de que la IA me inventó una cita de un autor muy famoso. ¿Por qué pasa esto? Me da un poco de miedo usarla para mis clases si no puedo confiar en ella.

**gemma3** (fails: none; ES 100%, 161 words)

> Es totalmente normal sentir esa preocupación, especialmente cuando se trata de la precisión académica. Lo que describes es un fenómeno conocido como **alucinación** de la IA.
> 
> Ocurre porque los modelos de lenguaje no "piensan" como nosotros; en lugar de eso, predicen la palabra más probable que sigue a la anterior basándose en patrones estadísticos. Si la predicción estadística es muy fuerte, el modelo puede generar una respuesta que suena extremadamente convincente y autorizada, aunque sea un dato falso.
> 
> Para evitarlo en tus clases, te sugiero estos pasos:
> 1. **Verificación cruzada**: Nunca tomes un dato, fecha o cita de la IA sin contrastarlo con fuentes académicas primarias.
> 2. **Uso com […]

**gemma4** (fails: none; ES 100%, 152 words)

> Es una duda muy válida y muy común. Lo que describes se llama **alucinación** (hallucination).
> 
> No es que la IA "mienta" a propósito, sino que su funcionamiento es diferente:
> 1. **Predicción de patrones**: La IA no "sabe" la verdad; predice cuál es la palabra más probable que sigue a la anterior basándose en patrones de texto que vio durante su entrenamiento.
> 2. **Coherencia sobre veracidad**: A veces, para que la frase suene natural y coherente, elige palabras que se parecen a datos reales, aunque no tengan fundamento.
> 3. **Falta de memoria externa**: Si no tiene una herramienta de búsqueda activa, no puede contrastar su texto con una fuente externa.
> 
> Un ejemplo: si le pides un resumen de u […]

### g0043 (STUDY, A2, normal): same checks, most different wording

**Learner:** Hola Alonso, tengo que hacer una presentation para mi jefe en la oficina. Soy de enfermería pero trabajo en finanzas y me pongo nerviosa. ¿Cómo puedo estructurar bien mi speech para no perderme?

**gemma3** (fails: none; ES 100%, 135 words)

> ¡Hola! Entiendo perfectamente, es normal sentirse así cuando el trabajo no es tu área de formación. Para que tu presentación sea un éxito y no te sientas tan nerviosa, te recomiendo seguir estos pasos:
> 
> 1. **Define el objetivo**: ¿Qué quieres que tu jefe aprenda o qué acción quieres que tome?
> 2. **Estructura clásica**: Empieza con una introducción clara, desarrolla tus puntos principales (máximo 3) y termina con un resumen y una llamada a la acción.
> 3. **Usa apoyos visuales**: No leas tus diapositivas; úsalas como guía. Menos texto y más gráficos o imágenes ayuda mucho.
> 
> Por ejemplo, si vas a hablar de un nuevo proceso financiero en el hospital, podrías decir: "Hoy les mostraré cómo este nue […]

**gemma4** (fails: none; ES 84%, 106 words)

> ¡Hola! Qué gusto saludarte. Es normal sentir nervios, pero si tienes una estructura clara, tu presentación fluirá con mucha más confianza. 
> 
> Para una presentación profesional, te sugiero este esquema:
> 
> 1. **Opening (Apertura):** Saluda, preséntate y menciona el tema principal.
> 2. **Body (Cuerpo):** Presenta tus puntos clave uno por uno. Usa palabras como *First*, *Second* y *Finally*.
> 3. **Conclusion (Cierre):** Resume lo más importante y abre espacio para preguntas.
> 
> Por ejemplo, si vas a hablar de un nuevo reporte financiero: 
> "Good morning. Today I will present the Q3 financial report. First, let's look at the revenue..."
> 
> ¿Te gustaría que intentáramos redactar una apertura corta para tu  […]

### g0018 (BLENDED, B2, normal): same checks, most different wording

**Learner:** Hola Alonso, soy Brenda de San Luis Potosí. Soy profesora de biotecnología y me está costando mucho leer la documentación de las nuevas herramientas de IA para investigación. El inglés técnico es muy pesado y siento que pierdo mucho tiempo buscando cada palabra en el traductor. ¿Cómo puedo mejorar esto sin detenerme cada cinco segundos?

**gemma3** (fails: none; ES 100%, 162 words)

> ¡Hola, Brenda! Qué gusto saludarte hasta San Luis. Entiendo perfectamente lo que dices; el inglés en la academia puede ser muy denso. No se trata de aprenderte todo de golpe, sino de entrenar tu cerebro para que reconozca patrones y conceptos técnicos.
> 
> Te sugiero este plan de tres pasos:
> 1. **Vocabulario contextual**: En lugar de listas de palabras, lee resúmenes o *abstracts* de artículos de tu área. Cuando veas un término como **reagent** o **protocol**, anótalo junto con su función, no solo su traducción.
> 2. **Visualización y diagramas**: Muchas herramientas de biotecnología tienen diagramas que usan términos técnicos en inglés. Intenta entender el flujo visual antes de leer la leyenda.
>  […]

**gemma4** (fails: none; ES 100%, 161 words)

> ¡Hola, Brenda! Mucho gusto. Entiendo perfectamente tu frustración; en el ámbito de la biotecnología, el inglés técnico es esencial, pero la lectura constante puede ser agotadora.
> 
> Para mejorar tu velocidad de lectura y comprensión sin depender del traductor, te sugiero enfocarte en estos puntos:
> 
> 1. **Vocabulario contextual**: En lugar de traducir palabra por palabra, aprende términos comunes en bloques. Por ejemplo, en biología, palabras como **upregulation**, **downregulation** o **assay** se entienden mejor en su contexto.
> 2. **Patrones gramaticales**: Muchas veces, las oraciones técnicas siguen estructuras similares. Si identificas el sujeto y el verbo, el resto de la frase (aunque no en […]

