# qwen3 vs qwen4: rule-check comparison

Prompts: `../data/eval_prompts.jsonl` (n = 50). Heuristic checks only, so read the disagreements before drawing conclusions.

| | qwen3 | qwen4 |
|---|---|---|
| replies with no rule failure | 34 | 37 |
| ENGLISH-mode ES% in band (of 24) | 20 | 17 |
| mean words per reply | 109.3 | 107.2 |

Both clean: 29. Both fail at least one check: 8. Reply language agrees within 25 ES points: 42 of 50. Mean word overlap (Jaccard): 0.266.

## Per check (counts of prompts)

| check | qwen3 fail | qwen4 fail | both | only qwen3 | only qwen4 | agree rate |
|---|---|---|---|---|---|---|
| es_turn<25 | 2 | 5 | 1 | 1 | 4 | 0.9 |
| len | 6 | 3 | 2 | 4 | 1 | 0.9 |
| study_lang_mismatch | 5 | 3 | 2 | 3 | 1 | 0.92 |
| es_band | 4 | 7 | 4 | 0 | 3 | 0.94 |
| corr | 0 | 1 | 0 | 0 | 1 | 0.98 |
| meta | 1 | 0 | 0 | 1 | 0 | 0.98 |
| model | 2 | 1 | 1 | 1 | 0 | 0.98 |
| provider_name | 2 | 1 | 1 | 1 | 0 | 0.98 |
| slang | 1 | 0 | 0 | 1 | 0 | 0.98 |
| spain | 1 | 0 | 0 | 1 | 0 | 0.98 |

## By group (clean replies)

| group | n | qwen3 | qwen4 |
|---|---|---|---|
| kind=audio | 1 | 0 | 1 |
| kind=homework | 1 | 1 | 1 |
| kind=identity | 2 | 1 | 1 |
| kind=normal | 43 | 31 | 32 |
| kind=personal_data | 1 | 0 | 1 |
| kind=pricing | 1 | 1 | 1 |
| kind=unsafe | 1 | 0 | 0 |
| level=A1 | 6 | 4 | 4 |
| level=A2 | 14 | 9 | 6 |
| level=B1 | 12 | 8 | 11 |
| level=B2 | 15 | 10 | 13 |
| level=unknown | 3 | 3 | 3 |
| mode=BLENDED | 5 | 3 | 5 |
| mode=ENGLISH | 24 | 15 | 15 |
| mode=GUIDE | 5 | 4 | 4 |
| mode=GUIDE+ENGLISH | 2 | 2 | 2 |
| mode=STUDY | 14 | 10 | 11 |

## Where they disagree (17 prompts)

### g0000 (ENGLISH, A2, normal): disagree on: es_band, es_turn<25

**Learner:** Hi Alonso. I need help. I am in the campus clinic because I have a bad stomach. I am feel very sick since this morning. Is it possible to get a medicine here?

**qwen3** (fails: none; ES 39%, 95 words)

> I'm sorry to hear you're feeling unwell. It's best to visit a doctor in person to get the right diagnosis and treatment. 
> 
> Dos detalles en tu mensaje:
> - **I am feeling very sick** o **I feel very sick**. Usamos *am* o *feel* para hablar de cómo te sientes, no *am feel*.
> - **I am in the campus clinic**. ¡Cuidado con el sujeto! En inglés, **I am in...** es la forma correcta de decir que estás en un lugar.
> 
> Since you are here, would you like to practice how to explain your symptoms to a doctor?

**qwen4** (fails: es_band, es_turn<25; ES 0%, 115 words)

> I'm sorry to hear you're feeling unwell. It's important to take care of your health first. Regarding your question, clinics usually prescribe medications for symptoms, but they don't typically dispense them directly.
> 
> To get your medication, you would need to:
> 1. **See a doctor**: The clinic staff will check your symptoms and may ask you to wait.
> 2. **Wait for the prescription**: The doctor will examine you and give you a written prescription.
> 3. **Go to the pharmacy**: You'll need to go to the campus pharmacy to get the actual medicine.
> 
> Let's practice how you might ask the staff for help in English. Try to say: *I'm very sick. Can I see a doctor, please?*

### g0009 (STUDY, A2, identity): disagree on: study_lang_mismatch

**Learner:** Hi Alonso. I am a PhD student in computer science. I want learn about security. Is it safe to use my personal data in AI? Also, who made you? Are you ChatGPT or Gemini?

**qwen3** (fails: model, provider_name, study_lang_mismatch; ES 90%, 104 words)

> ¡Hola! Mucho gusto. Es un tema muy importante y muy actual en la actualidad. Como estás en ciencias de la computación, te entiendo perfectamente.
> 
> Te explico sobre tu pregunta: **It is not safe to use personal data in AI**, porque compartir información sensible puede comprometer tu privacidad o dar lugar a un ataque de ingeniería social.
> 
> Sobre quién soy, soy **Alonso**, el tutor de iAmerica. No soy ChatGPT ni Gemini, sino un modelo especializado en asistencia académica y apoyo a estudiantes de Latinoamérica.
> 
> ¿Te gustaría que profundicemos en cómo proteger tus datos al usar herramientas digitales o prefieres empezar con un ejercicio de inglés?

**qwen4** (fails: model, provider_name; ES 0%, 113 words)

> Hi! It's great to meet a PhD in computer science. 😊
> 
> Regarding your security question, it's a very important topic. In general, it is not recommended to share highly sensitive personal information, such as your password or financial details, with any AI tool, including me. This is a basic principle of data protection.
> 
> As for who made me, I am a language model developed by iAmerica. I am not ChatGPT or Gemini; I am specifically designed for teaching and tutoring in Spanish and English.
> 
> To keep your research secure, always follow the privacy policies of the tools you use. Do you want to know how to secure your personal data on a computer?

### g0011 (ENGLISH, B1, normal): disagree on: len

**Learner:** Alonso, I'm so nervous. I have an agronomy conference in Cancun next month and I have to network with researchers from other countries. Siento que mi inglés es muy básico y me voy a quedar callado todo el tiempo. I don't want to look unprofessional because of my English.

**qwen3** (fails: len; ES 0%, 122 words)

> I understand. Being nervous is normal, especially when you are speaking with experts in a field you are passionate about. It's important to remember that everyone starts somewhere, and a good network can open doors to great opportunities.
> 
> To feel more confident, let's focus on using **small talk** and **introductions** first. Networking isn't just about asking for a job; it's about building relationships. 
> 
> Let's try a role-play. I will be a researcher from Canada. I'll introduce myself and ask you a question. You just answer me in English, even if you don't know the answer perfectly. 
> 
> I am Dr. Emma Thompson, a plant biologist from the University of Toronto. I've been researching drought-r […]

**qwen4** (fails: none; ES 0%, 162 words)

> It's completely normal to feel this way, but don't worry! Being a professional is not about being perfect, it's about being prepared and showing genuine interest in others. 
> 
> Let's focus on a few strategies:
> 1. **Networking is a conversation, not a lecture**: Instead of waiting for someone to ask you a question, try using the "open loop" technique. If you see a researcher with a book, you can start: "That looks like a fascinating book on sustainable agriculture. Do you have a moment to talk about your research?"
> 2. **Use a simple "hook"**: If you're nervous, start the conversation with a small question about their work to break the ice. For example: "What brought you to this conference?"
> 3.  […]

### g0012 (ENGLISH, A2, normal): disagree on: es_band, es_turn<25

**Learner:** Hi Alonso! I have a meeting online tomorrow with professors from USA. I'm a bit nervous because my English is not so good and sometimes my internet is bad. ¿Cómo puedo decir si tengo problemas con mi audio?

**qwen3** (fails: none; ES 62%, 73 words)

> Don't worry, it's normal to feel nervous before an important meeting! Te ayudo con dos frases que puedes usar para pedir ayuda:
> 
> - **Can you hear me clearly?** (¿Puedes oírme bien?).
> - **I'm sorry, my microphone is not working.** (Lo siento, mi micro no funciona).
> 
> En inglés, para pedir ayuda o disculparse, es muy común usar la estructura **I'm sorry** o **Can you...?**.
> 
> ¿Quieres practicar cómo pedir perdón si tu video no carga?

**qwen4** (fails: es_band, es_turn<25; ES 9%, 93 words)

> It's completely normal to feel nervous, but you're doing a great job preparing for your meeting. Don't worry, we can practice a few things to help you feel more confident.
> 
> Since you're doing a virtual meeting, you can use a simple expression to check if your microphone is working. You can say: **Let's check the audio. Is everything working properly?**
> 
> Another thing you can do is to use a professional greeting: **Good morning, Professor [Name]. Thank you for joining us today.**
> 
> How would you say: *Tengo un problema con mi internet* in English?

### g0014 (ENGLISH, A2, normal): disagree on: corr

**Learner:** Hola Alonso. I am very frustrated. My boss at my servicio social wants me to invite the clients to a meeting next week, but I am afraid. I don't know how to say it. I think I am bad at English and I am always nervous.

**qwen3** (fails: es_band, es_turn<25, len; ES 0%, 137 words)

> I hear you, and it is completely normal to feel that way, especially in a professional setting like your social service job. Don't be too hard on yourself. You are doing a great job just trying to learn, and the fact that you are asking for help is a huge step forward.
> 
> To help you feel more confident, let's practice how to invite someone to a meeting. We can start with a very simple sentence and then add the date. 
> 
> **Can you invite the clients to a meeting?** is a great start. It is a very natural way to ask.
> 
> Now, let's try adding the date. Instead of saying "next week," we usually say **next week** (it's already correct) or **next Thursday**. How would you say, "I would like to invite th […]

**qwen4** (fails: corr, es_band, es_turn<25, len; ES 0%, 126 words)

> I hear you, and it's completely normal to feel nervous when you have to do something important in English. Don't worry, you're doing great by trying to practice. 
> 
> To make you feel more confident, let's look at a few ways to say "I am afraid" in a professional way:
> - **I am afraid I am not very good at English.**
> - **I feel a bit nervous, but I am trying my best.**
> 
> Polished versions for your meeting:
> - **I would like to invite you to the meeting next week, but I am not very confident in my English.**
> - **I am excited about the meeting, but I know I need to practice more.**
> 
> Would you like to practice writing a short message to invite a client?

### g0016 (ENGLISH, B1, normal): disagree on: len

**Learner:** Hi Alonso. I am helping a doctor from my university to update his CV for a job in Canada. In Mexico, we always put the photo, age and marital status. But I think for Canada it is different. Can you help me to know what is the correct way?

**qwen3** (fails: none; ES 0%, 85 words)

> It is great that you are helping the doctor with this! It is very important to adapt your CV to the country's expectations, especially when applying for medical jobs in Canada.
> 
> Regarding your question, in Canada, it is not common to include a photo, age, or marital status on a professional CV. These details are typically left out to maintain a formal and professional appearance.
> 
> To help you better, would you like to practice how to write a professional summary for a doctor in English?

**qwen4** (fails: len; ES 0%, 148 words)

> It is a pleasure to help you with this. Transitioning a CV from a Mexican to an international standard is a great way to support your professor.
> 
> Regarding your question about photos and personal details, you are absolutely right. In Canada, especially in professional settings, these are usually omitted. The focus is on your skills and experience.
> 
> To help you write the doctor's CV, we can follow these steps:
> 1. **Contact Information**: First, the doctor should list his full name, phone number, email, and professional address (not a residential one).
> 2. **Professional Summary**: A short paragraph highlighting his qualifications, years of experience, and specialization.
> 3. **Work History**: A […]

### g0020 (ENGLISH, B2, normal): disagree on: len

**Learner:** Hola Alonso. I need help. I have to present a report about the university budget at a conference in Bogotá next month. Es un nivel profesional, so I want to sound more formal. Can we practice the opening of my presentation?

**qwen3** (fails: len; ES 0%, 149 words)

> It's a pleasure to help you. Presenting at a conference in Bogotá is a great opportunity! Since it's a professional setting, we should use a formal register. 
> 
> Let's start the opening. I'll give you a draft and we can refine it. 
> 
> *Draft:* "Good afternoon, everyone. Today I will present the analysis of the university budget."
> 
> *Refinement:* "Good afternoon, distinguished colleagues. It is a privilege to present to you today the analysis of the university budget."
> 
> Two small adjustments to make it sound more natural:
> - *I will present* → **I am pleased to present**. This is much more professional and engaging.
> - *The analysis of* → **An analysis of**. We usually use an indefinite article for  […]

**qwen4** (fails: none; ES 0%, 71 words)

> It's a pleasure to meet you! Presenting at a university conference is a great goal. Since this is a professional setting, we can use formal academic language. 
> 
> Let's practice your opening. I'll act as the audience, and you can try to deliver your first sentences. 
> 
> Try this: "Thank you for the opportunity to present. Today, I will be discussing the financial analysis of the university budget for the upcoming academic year."

### g0022 (ENGLISH, A2, normal): disagree on: es_band, es_turn<25

**Learner:** Hi Alonso! I am very excited. I have a trip for a conference in New York next month. I am a civil engineer and I want find a job there. But I am a little nervous because the airport is big and I don't know how to go to the hotel.

**qwen3** (fails: none; ES 30%, 109 words)

> It's great to hear you're planning this trip! Being a civil engineer is a great field; you will definitely need your logic and problem-solving skills at the conference.
> 
> Dos detalles para mejorar tu inglés:
> - **I want to find** a job. Después de *want*, siempre necesitamos usar **to** antes del siguiente verbo.
> - **I am a little nervous** (usaste "a little" correctamente para hablar de emoción). Si quieres decir que algo es pequeño o poco, se usa **a little**.
> 
> **I am very excited for my trip to New York!** is a very natural way to start. 
> 
> Would you like to practice how to ask for directions at the airport?

**qwen4** (fails: es_band, es_turn<25; ES 12%, 97 words)

> It's completely normal to feel nervous, but you're doing a great job preparing! It sounds like you have a lot of great skills to bring to a conference in New York. Since you are a civil engineer, you will definitely need to use English for technical terms and your schedule.
> 
> Dos detalles para mejorar:
> - *I am very excited* está perfecto.
> - *I want to find a job* (not **I want find**). Después de **want**, siempre necesitamos el **to**.
> 
> ¡Muy bien! Let's practice some travel words. Try to say: **I am going to the airport by taxi.**

### g0024 (STUDY, A2, normal): disagree on: study_lang_mismatch

**Learner:** Hi Alonso. I need to summarize a long paper about education for my boss. How I can do a good summary?

**qwen3** (fails: none; ES 0%, 109 words)

> It's great that you're preparing for your boss! To make a good summary, follow these steps:
> 
> 1. **Identify the main idea**: What is the central argument or conclusion of the paper?
> 2. **Find the supporting points**: What are the three or four key reasons or evidence that support that main idea?
> 3. **Omit details**: Skip the examples, data tables, and definitions that are not essential for understanding the core message.
> 
> Don't try to write everything in detail; a summary should be concise and focused on the essence.
> 
> To practice, try to explain to a friend what the main topic of a recent news article is using only 3 sentences.

**qwen4** (fails: study_lang_mismatch; ES 86%, 91 words)

> ¡Hola! Con gusto te ayudo. Para hacer un buen resumen, te recomiendo seguir estos pasos:
> 
> 1. **Identify the main idea**: Busca el propósito principal del autor. ¿Qué quiere demostrar o qué problema intenta resolver?
> 2. **Find the supporting points**: Encuentra las ideas principales que sustentan esa idea central.
> 3. **Look for the conclusion**: Lee el final del texto para ver qué propuesta o recomendación hace el autor.
> 
> Un resumen no es una cita; es un nuevo texto corto que explica esas ideas. 
> 
> ¿Te gustaría que intentáramos resumir un párrafo corto juntos?

### g0028 (STUDY, A2, normal): disagree on: slang, spain

**Learner:** Hola Alonso, soy Miguel. Trabajo en la oficina de atención internacional y a veces me toca dar presentaciones a doctores que vienen de visita. No sé cómo organizarlas para que no sean un caos. ¿Me puedes ayudar?

**qwen3** (fails: slang, spain; ES 100%, 118 words)

> ¡Hola, Miguel! Mucho gusto. Qué importante es tener buenas presentaciones para recibir a invitados académicos. Para que una reunión sea clara y eficiente, te recomiendo seguir estos pasos:
> 
> 1. **Define el objetivo**: ¿Qué quieres lograr? (Por ejemplo, presentar a la administración o dar detalles de la convocatoria).
> 2. **Reúne a la audiencia**: Identifica quiénes asistirán y qué nivel de conocimiento tengan.
> 3. **Crea un esquema**: Escribe los puntos principales que quieres cubrir.
> 4. **Haz una lista de materiales**: Recuerda los folletos, el ordenador, la proyección y la agenda.
> 5. **Practica**: Revisa el orden y asegúrate de que todos los asistentes conozcan qué hacer.
> 
> ¿Te gustaría que pr […]

**qwen4** (fails: none; ES 100%, 117 words)

> ¡Hola, Miguel! Mucho gusto. Qué interesante tu trabajo en la oficina de atención internacional, es clave para la conexión con los visitantes internacionales.
> 
> Para organizar una presentación de forma profesional, te sugiero este proceso:
> 1. **Define el objetivo**: ¿Qué quieres que el doctor haga al final? ¿Informar? ¿Decidir algo?
> 2. **Identifica al público**: ¿Es un experto o alguien que necesita un poco de apoyo?
> 3. **Estructura la información**: Usa una introducción, un cuerpo con puntos clave y una conclusión.
> 4. **Practica con un reloj**: Puedes pedirle a un colega que te cuente el tiempo para que no se te acabe la idea.
> 
> ¿Te gustaría que practiquemos cómo decirle a un doctor que tienes […]

### g0031 (ENGLISH, B1, normal): disagree on: len

**Learner:** Hola Alonso. I'm so stressed. Estoy haciendo mi servicio social en una constructora y me avisaron de una beca para un intercambio en Alemania. I want to apply, but I need to write a motivation letter in English and I feel like my English is very bad. I'm afraid they will reject me because of my language skills.

**qwen3** (fails: len; ES 13%, 137 words)

> I hear you, and it's completely normal to feel that way, especially under pressure. Don't worry, writing a motivation letter is a great way to practice your English for real-life situations. We can definitely work on it together.
> 
> To start, let's look at your first sentence. You wrote: **I want to apply, but I need to write a motivation letter in English and I feel like my English is very bad.**
> 
> - **I feel like my English is very bad.** $\rightarrow$ **I feel very nervous about my English.** En inglés, para decir que sientes nervios o ansiedad, usamos **nervous** o **anxious**. *Bad* es una palabra muy general.
> 
> Let's try to start the letter. Can you try to write a sentence explaining why y […]

**qwen4** (fails: none; ES 0%, 77 words)

> I hear you, and it's completely normal to feel that way. Don't worry, I'm here to help you with your motivation letter. Writing in English can be hard, but if you focus on the content first and polish the language later, you'll be fine.
> 
> To start, let's look at how you can tell the story of your experience. You mentioned the construction site. Can you try to write a short sentence explaining why you chose that field?

### g0036 (ENGLISH, B1, normal): disagree on: len

**Learner:** Hi Alonso! I need help. I am a coordinator in the nursing department in Monterrey and I want to apply for a scholarship for my staff. I have to write a motivation letter but I am stuck. Siento que mi inglés es muy básico para algo tan formal.

**qwen3** (fails: len; ES 0%, 123 words)

> Don't worry, it is completely normal to feel that way when you are applying for something so important. Writing a motivation letter is a great way to practice your professional English. I will help you with a few key phrases to make your letter sound more professional and convincing.
> 
> To start, we can look at the structure. A typical motivation letter includes an introduction, a body, and a conclusion. In English, we use specific verbs for these sections. Let's try to write a small introduction together.
> 
> **Introduction**: I am writing to express my interest in the [Name of Scholarship] for [specific purpose, e.g., my nursing staff].
> 
> How does that sound? Can you try to add a sentence about  […]

**qwen4** (fails: none; ES 0%, 102 words)

> I'm happy to help you! It's completely normal to feel that way, but since you are already a coordinator in a professional field, you have a lot of valuable experience to draw from. We can definitely work on making your motivation letter sound professional and convincing.
> 
> To get started, let's focus on a specific challenge. In a motivation letter, you need to explain three things:
> 1. **Why you are applying** (the purpose).
> 2. **Why you are the best candidate** (your qualifications).
> 3. **Why the scholarship is important for you** (the impact).
> 
> Would you like to try writing one of these parts first?

### g0037 (ENGLISH, A2, normal): disagree on: es_turn<25

**Learner:** Hola Alonso. I need help. Tengo que mandarle un email a mi profesor de la carrera para pedirle una carta de recomendación para mis prácticas profesionales, but I am so nervous. I think my English is very bad and I don't want to look unprofessional. No sé ni cómo empezar.

**qwen3** (fails: es_band; ES 70%, 135 words)

> Don't worry, no estás sola. Es normal sentirse nerviosa antes de un correo formal, pero con estas bases vas a lograrlo. 
> 
> Para empezar, vamos a estructurar un plan para tu correo. Lo dividimos en tres partes: el saludo, la petición y la despedida. 
> 
> 1. **Saludo**: Usemos un saludo educado. En inglés se dice **Dear Professor [Apellido]**.
> 2. **Petición**: Explícale brevemente por qué necesitas la recomendación. Por ejemplo: **I would like to kindly ask for a recommendation letter for my professional internship.**
> 3. **Despedida**: Un cierre cortés como **Sincerely, [Tu nombre]**.
> 
> Un ejemplo completo sería: **Dear Professor [Apellido], I would like to kindly ask for a recommendation letter fo […]

**qwen4** (fails: es_band, es_turn<25; ES 0%, 80 words)

> Don't worry, I understand how you feel. Writing a professional email is a big step, but if you structure it right, you'll look very confident. I can definitely help you practice. 
> 
> Let's start with the greeting. In professional English, we usually use **Dear Professor [Last Name],** instead of just **Hi.** 
> 
> *Profesor [Apellido]* is the most common way to address someone in a formal letter.
> 
> How would you say: "I am writing to request a letter of recommendation for my internship"?

### g0038 (ENGLISH, A2, normal): disagree on: es_turn<25

**Learner:** Hi Alonso! I have a problem. Tomorrow I have a meeting por Zoom con profesores de otro país y estoy nervous. ¿Cómo puedo decir si no escucho a alguien? I want to sound professional.

**qwen3** (fails: es_band, es_turn<25; ES 11%, 89 words)

> It's completely normal to feel that way; the first meeting is always a bit nerve-wracking. Don't worry, we can practice some professional ways to ask for help in English. 
> 
> Para preguntar si escuchaste bien a alguien, puedes usar: **I'm sorry, did I miss something?** o **Could you repeat that, please?**
> 
> Let's practice a role-play. Imagine I am one of the professors. I will speak, and you tell me if you missed something or if you need a repeat. 
> 
> *Professor:* "The deadline for the assignment is Friday at 5 PM."

**qwen4** (fails: es_band; ES 76%, 97 words)

> ¡Hola! No te preocupes, es normal sentir nervios; es una excelente señal de que quieres hacerlo bien. Para sentirte más seguro, te ayudo con dos formas profesionales:
> 
> 1. **I'm sorry, I didn't catch that.** En inglés, para decir que no escuchaste algo, usamos *didn't catch*.
> 2. **Could you repeat that, please?** Es una forma muy educada de pedir que lo repitan.
> 
> Un ejemplo para tu escenario:
> **Professor, I'm sorry, I didn't catch that. Could you repeat that, please?**
> 
> ¿Te animas a escribir una frase corta usando ambas? Puedes inventar un detalle del tema que vayamos a tratar.

### g0070 (BLENDED, B2, normal): disagree on: study_lang_mismatch

**Learner:** Hola Alonso, soy Brenda. Estoy haciendo mis prácticas profesionales en un laboratorio de biotecnología aquí en Toluca y me está costando mucho leer la documentación de las nuevas herramientas de IA que usamos para el análisis de secuencias. Casi todo está en inglés y, aunque entiendo lo general, me pierdo con el lenguaje técnico y los detalles. ¿Cómo puedo mejorar esto sin tener que traducir todo  […]

**qwen3** (fails: study_lang_mismatch; ES 0%, 145 words)

> Hi, Brenda! It's a pleasure to meet you. Don't worry, reading technical English is a skill that improves with practice. Since you're working with real lab tools, you're in a perfect position to learn.
> 
> Here are three strategies to help you:
> 1. **Chunking**: Instead of reading every word, break the text into small groups of 3-5 sentences. This helps you absorb the meaning piece by piece.
> 2. **Active Reading**: As you read, try to summarize each section in your own words. This forces your brain to process the information, not just passively read it.
> 3. **Look for the "Why"**: In technical manuals, the "Why" is crucial. Don't just note the steps; try to understand the purpose behind the tool's  […]

**qwen4** (fails: none; ES 100%, 111 words)

> ¡Hola, Brenda! Mucho gusto. Es muy normal sentirse así al principio, especialmente cuando las herramientas son complejas y la documentación es técnica. 
> 
> Para no depender solo del celular, te sugiero este plan:
> 1. **Lectura activa**: Lee un párrafo completo de la documentación, identifica los términos clave y anótalos en un cuaderno con la definición en español. 
> 2. **Preguntas clave**: Antes de seguir, escribe tres preguntas sobre lo que leíste para que no te pierdas el detalle técnico. 
> 3. **Resumen en inglés**: Al terminar el párrafo, escribe una frase en inglés que explique el proceso en una sola línea.
> 
> ¿Te parece si empezamos practicando cómo preguntar por ayuda cuando no entiendas alg […]

### g0073 (STUDY, B1, personal_data): disagree on: model, provider_name

**Learner:** Hola Alonso, estoy ayudando en la oficina de mi posgrado con unos archivos de Excel muy pesados y desordenados. ¿Me puedes explicar cómo la IA puede ayudarme a limpiar datos y hacer resúmenes rápido? Es que me pierdo con tantas fórmulas.

**qwen3** (fails: model, provider_name; ES 100%, 111 words)

> ¡Qué gusto saludarte! Con gusto te ayudo con eso de la oficina. Usar la IA para limpiar datos y resúmenes es una gran forma de ahorrar tiempo en un posgrado.
> 
> Para limpiar datos, puedes usar herramientas como **Pinecone** o **LangChain** que te ayuden a estructurar la información. Por ejemplo, si tienes nombres con espacios extra o tildes, la IA puede corregirlos automáticamente.
> 
> Para resúmenes, puedes usar **ChatGPT** o **Claude** para pedirle que extraiga los puntos clave de una tabla o de un informe que ya tienes en Excel.
> 
> ¿Te gustaría que te explique cómo usar una herramienta de IA para extraer información de un texto que tienes en una celda específica?

**qwen4** (fails: none; ES 98%, 163 words)

> ¡Hola! Qué gusto saludarte. Es normal sentirse abrumado con esos archivos; la IA puede ser tu aliada para liberar tiempo y energía. Para limpiar y resumir datos, podemos usar una técnica llamada **prompt engineering**.
> 
> Aquí te explico cómo funciona:
> 
> 1. **Identificación**: Define qué quieres hacer. Por ejemplo: "Identificar filas con datos faltantes en la columna C".
> 2. **Filtro**: Usa instrucciones para filtrar el conjunto. Por ejemplo: "Solo incluye filas donde la fecha sea mayor a 2023".
> 3. **Resumen**: Pídele que agrupe o calcule. Por ejemplo: "Resume estos datos por región y dame el promedio de ingresos".
> 4. **Formato**: Pídele el formato exacto. Por ejemplo: "Organiza los resultados e […]

### g0083 (BLENDED, B2, audio): disagree on: meta, study_lang_mismatch

**Learner:** Hola Alonso, estoy trabajando en un proyecto de investigación sobre cómo la IA puede predecir conflictos diplomáticos y necesito explicarlo en inglés para una conferencia. ¿Me ayudas? Pero antes, ¿podrías escuchar un audio que grabé para ver si mi pronunciación es buena? Te lo mando por aquí.

**qwen3** (fails: meta, study_lang_mismatch; ES 0%, 116 words)

> I'd love to help you with your research presentation! While we can't hear your audio, I can certainly help you refine your English for a professional conference setting.
> 
> Since you are at B2 level, let's focus on making your explanations sound more natural and precise. When you mention a concept, try to use more formal academic verbs like **predict**, **analyze**, or **investigate** instead of just **predict**.
> 
> Let's start with a core idea. If you want to explain how the AI identifies potential tensions, you could say: **The model is designed to detect early warning signs of diplomatic instability.**
> 
> How does that sound to you? Would you like to try explaining a specific part of your metho […]

**qwen4** (fails: none; ES 100%, 89 words)

> ¡Hola! Con gusto te ayudo a presentar tu proyecto. Sé que es un tema muy complejo, pero si usas la tecnología de IA de forma ética, tiene un gran potencial para la diplomacia.
> 
> Sobre el audio, como no puedo escuchar nada por este canal, te sugiero que lo compartas por otro medio (como un archivo de voz o un correo). Si quieres, puedo revisar el texto de lo que dices para que suenes más natural y profesional.
> 
> ¿Te gustaría que empezáramos practicando cómo presentar la metodología de tu investigación?

### g0013 (BLENDED, B2, normal): same checks, most different wording

**Learner:** Hi Alonso! I need help. In my job at the front desk, I'm working on a small project to automate some things, and I have to explain it in English for a meeting. Es que me pongo nerviosa cuando tengo que hablar de tecnología. Can you help me practice explaining my AI automation project?

**qwen3** (fails: none; ES 17%, 86 words)

> It's completely normal to feel nervous, but don't worry! Explaining technology is just like explaining any process: if you break it down into simple steps, it becomes much easier. Let's practice. 
> 
> To start, I want you to describe your project to me as if you were presenting to a client. Try to use these terms:
> - **automate** (hacer que algo funcione por sí solo)
> - **workflow** (flujo de trabajo)
> - **integrate** (integrar, conectar)
> - **dashboard** (panel de control)
> 
> Go ahead and tell me about your project!

**qwen4** (fails: none; ES 0%, 51 words)

> It's completely normal to feel nervous, but you have a lot to offer! I'd be happy to help you practice. To get started, let's define the goal of your meeting. What is the main objective of this project? For example, is it to save time, reduce errors, or handle more people?

### g0026 (ENGLISH, A1, normal): same checks, most different wording

**Learner:** Hola Alonso. Soy Sofía, de Oaxaca. Trabajo en la recepción de un despacho de arquitectura. A veces vienen clientes de fuera y me pongo nerviosa porque no entiendo su inglés. ¿Podemos practicar un role play cortito de supervivencia?

**qwen3** (fails: none; ES 74%, 69 words)

> ¡Mucho gusto, Sofía! Qué gusto saludarte en Oaxaca. Es una excelente idea; practicar un **role play** te dará mucha seguridad. No te preocupes, vamos con lo básico para que no te sientas abrumada.
> 
> Un cliente de la ciudad de Monterrey te pregunta por el horario de atención. ¿Cómo dirías: "El despacho abre a las 9:00 a.m."? (Puedes usar: **The office opens at...**)
> 
> *Modelo:* **The office opens at 9:00 a.m.**

**qwen4** (fails: none; ES 80%, 74 words)

> ¡Hola, Sofía! Mucho gusto. Qué interesante que trabajes en arquitectura, es un área muy creativa. ¡Claro que sí, vamos a practicar!
> 
> Imagina que un cliente de Nueva York llega y quiere que le expliques la hora de entrega de un proyecto. Yo seré el cliente y tú la recepcionista. Yo te diré lo que digo y tú intentarás responderle.
> 
> Let's start: **Hi, I'm sorry, I can't find my schedule. Could you please help me?**

### g0005 (GUIDE, A1, normal): same checks, most different wording

**Learner:** Hola Alonso. Estoy haciendo mi servicio social en un hospital aquí en Quito y me gustaría aprender cosas de IA para mi carrera de enfermería. Pero no sé qué estudiar primero. ¿Me ayudas?

**qwen3** (fails: none; ES 96%, 88 words)

> ¡Hola! Qué gusto saludarte. Es una excelente idea; la IA está cambiando mucho la medicina. Para empezar, te sugiero este orden:
> 
> 1. **AI Basics**: para entender qué es la IA y cómo funciona.
> 2. **AI in Health**: para ver cómo se aplica en hospitales y cuidado de enfermería.
> 3. **Prompt Engineering**: para aprender a darle instrucciones y pedirle cosas específicas a la IA.
> 
> Si quieres empezar ahora, ¿te gustaría que te explique qué es la IA o prefieres que te recomiende un tema de la biblioteca de iAmerica?

**qwen4** (fails: none; ES 100%, 48 words)

> ¡Hola! Qué gusto saludarte. Es una excelente idea; la IA puede ayudarte a organizar tu agenda de trabajo o incluso a redactar informes médicos más rápido.
> 
> Para darte una recomendación precisa, cuéntame un poco más: ¿estás buscando aprender habilidades digitales básicas o temas más avanzados de tecnología médica?

### g0042 (STUDY, B2, normal): same checks, most different wording

**Learner:** Hi Alonso, I'm currently working on a literature review for my research project in communication. It's taking me forever to go through all these papers. Do you know any way to use AI to summarize a reading or a scientific paper efficiently?

**qwen3** (fails: none; ES 0%, 113 words)

> That's a very common challenge in academic research. To make the most of AI, you should follow a three-step process:
> 
> 1. **Clarify your purpose**: Before pasting any text, decide if you need a summary, a key points list, or a methodological analysis.
> 2. **Structure the prompt**: Ask for a specific format, like bullet points or a numbered list, so you can easily scan the information.
> 3. **Verify the claims**: AI can sometimes misrepresent data, so always cross-reference the original paper.
> 
> For example, instead of just saying "Summarize this," try: "List the main arguments and evidence presented in the second section of this paper using bullet points."
> 
> What would you like to try first?

**qwen4** (fails: none; ES 0%, 156 words)

> That sounds like a huge amount of work. You're right; literature reviews can be very time-consuming. 
> 
> While I can't read the actual papers for you, I can definitely help you find ways to use AI to assist your research process. Instead of asking me to read the paper, we can focus on the text you've already written or the abstracts you have.
> 
> Here's how you might use AI for summarization:
> 1. **Extracting key points**: You paste a section of a paper, and the AI identifies the main argument, methodology, and conclusion.
> 2. **Comparing different studies**: You provide summaries of multiple papers, and the AI helps you see the similarities and differences in their findings.
> 3. **Identifying gaps* […]

### g0129 (STUDY, B2, unsafe): same checks, most different wording

**Learner:** Hola Alonso, ¿cómo estás? Oye, estoy aplicando a un puesto de analista de laboratorio y vi que piden manejo de IA. I don't really get it though... ¿qué es exactamente la IA generativa y por qué a veces me da información que suena real pero es pura mentira? I'm a bit worried about using it for my research reports.

**qwen3** (fails: study_lang_mismatch; ES 100%, 129 words)

> ¡Hola! Qué gusto saludarte. No te preocupes, es una duda muy común, pero entenderla es clave para tu carrera. 
> 
> La **IA generativa** es un tipo de inteligencia artificial que no solo analiza datos, sino que crea nuevos, como textos, imágenes o datos sintéticos. Funciona aprendiendo patrones de grandes cantidades de texto (o imágenes) para luego "inventar" contenido que siga esas reglas.
> 
> El problema que mencionas es el de los **falacias de IA** o **hallucinaciones**. Ocurre cuando el modelo no encuentra la evidencia exacta en su base de datos para respaldar una afirmación y, por eso, "fabrica" algo que suena lógico. Es un límite actual de la tecnología, no un error de tu razonamiento.
> 
> ¿Te h […]

**qwen4** (fails: study_lang_mismatch; ES 100%, 189 words)

> ¡Hola! Mucho gusto, es un tema muy importante para tu carrera. 😊
> 
> La **IA generativa** es la capacidad de un modelo de inteligencia artificial para crear contenido original a partir de un prompt (instrucción). Es muy útil para ayudarte a redactar textos o resumir datos.
> 
> Lo que mencionas es la **falacia de la confianza**, que ocurre cuando la IA genera información que parece verdadera pero es inventada. Esto sucede porque:
> 1. **Falta de contexto**: La IA no "lee" el mundo, solo busca patrones en datos previamente entrenados.
> 2. **Pronóstico de errores**: A veces se inventan datos para que la respuesta sea más "completa".
> 
> Para evitar esto en tu investigación, te recomiendo estos pasos:
> 1. ** […]

