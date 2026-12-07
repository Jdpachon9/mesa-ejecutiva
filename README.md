# Mesa ejecutiva: cinco vicepresidencias de IA que buscan cómo hacer rentable un proyecto fintech

**Proyecto de portafolio · Asesora a [Quilate](https://github.com/Jdpachon9/quilate), soluciones financieras para mineros, otro proyecto del portafolio**

> **En corto:** cada mañana, cinco vicepresidencias de IA (Monetización, Producto, Tecnología y Desarrollo, Seguridad y Gobernanza, y Marketing y Comercial) conversan con el chat de WhatsApp del proyecto (30 conversaciones cada una, con el mismo código del chat), leen artículos reales de los últimos 30 días, miden la hoja de inscritos del piloto y el código, y cada una propone una mejora con su efecto en dinero: quién paga y cuánto, o qué costo baja. La mesa tiene un solo foco: **cómo gana dinero el proyecto**. El código comprueba que cada cita esté palabra por palabra en el artículo o en la conversación de donde sale, y que cada cifra del proyecto esté copiada tal cual de su repositorio o de las mediciones del día; una propuesta sin respaldo verificable no entra a las decisiones. Gobernanza revisa a las demás, sobre todo que cada cobro sea legal, y el acta llega como página web y como issue con casillas para aprobar o descartar desde el celular. Con esas decisiones, la mesa aprende qué temas proponer: usa muestreo de Thompson, un algoritmo de aprendizaje por refuerzo.

**El acta del día:** [jdpachon9.github.io/mesa-ejecutiva](https://jdpachon9.github.io/mesa-ejecutiva/)

**Estado: lista para su primera sesión con el proyecto fintech.** Del 30 de noviembre al 4 de diciembre de 2026 asesoró a PriceX, un asistente de compras del mismo portafolio (actas 1 a 4); desde el 5 de diciembre asesora a Quilate, el proyecto fintech para la pequeña y mediana minería de cualquier mineral: oro, esmeraldas, carbón, minerales críticos y los demás.

- [x] Lee el repositorio real del proyecto en cada sesión: README, reglas de reparto de cada venta, lo que el chat responde sobre dinero, sus límites y los últimos cambios
- [x] Cada vicepresidencia conversa con el chat real antes de proponer: inscripciones, simulaciones de venta y preguntas sobre precios
- [x] Cada propuesta trae su efecto en dinero
- [x] Investiga con artículos de los últimos 30 días, abiertos en su sitio original y respetando el robots.txt de cada sitio
- [x] Citas y cifras comprobadas por el código; sin respaldo, la propuesta no entra a las decisiones
- [x] Revisión de Gobernanza, puntaje ICE, memoria de propuestas y decisiones, y aprendizaje con muestreo de Thompson
- [x] Acta diaria en tres formas: página web, Markdown e issue con casillas
- [x] 40 pruebas del código, una con el código real del chat
- [ ] Leer la hoja de inscritos del piloto, cuando el chat esté publicado en WhatsApp
- [ ] Un modelo que prediga qué propuestas se aprueban, cuando haya unas 60 decisiones

---

## 1. Por qué existe

Una fintech pequeña vive o muere por una pregunta: quién paga, cuánto y cuándo deja utilidad. Quien la lleva tiene que cruzar a la vez precios, costos de operar, lo que la ley permite cobrar, lo que el producto ya hace y a quién venderle primero. Nadie alcanza a leer todo lo que pasa en esas cinco áreas cada semana, ni a cruzarlo con lo que de verdad responde su propio producto.

La mesa hace esa lectura todos los días y la convierte en propuestas que se deciden en un minuto. Y no se queda en lo que lee: antes de proponer, cada vicepresidencia usa el chat del proyecto como lo usaría un minero, un comprador de oro o un banco, para que sus ideas salgan también de lo que vio, por ejemplo de las preguntas de precios que el chat no supo responder. La IA lee y redacta; el código pone las reglas (citas comprobadas, cifras verificadas, puntaje auditable); la persona decide. **Lo que un agente afirma tiene que tener respaldo literal en un texto que no escribió él.**

## 2. Qué es real y cómo se comprueba

| Lo que usa la mesa | De dónde sale | Cómo se comprueba |
|---|---|---|
| Artículos | GDELT, un índice público y gratuito de noticias de todo el mundo; cada artículo se abre en su sitio original | Cada cita de una propuesta tiene que estar palabra por palabra en el texto que la mesa leyó. Si no está, no cuenta y el acta lo marca |
| Datos del proyecto | Su repositorio, [Jdpachon9/quilate](https://github.com/Jdpachon9/quilate), descargado en cada sesión; el código se lee como texto, sin ejecutarlo | Cada cifra del proyecto que cite una propuesta tiene que estar copiada tal cual de lo que se leyó del repositorio o de las mediciones del día |
| Uso real | La hoja de Google Sheets donde el chat guarda a los inscritos del piloto | De la hoja solo salen totales y porcentajes; una pregunta se detalla solo con 5 respuestas o más. Nunca salen nombres, teléfonos ni municipios |
| Uso de la mesa | Cada vicepresidencia escribe sus conversaciones y se las hace al chat con su mismo código y la misma ficha de la IA | Lo que cite de esas conversaciones tiene que estar tal cual en lo que escribió o en la respuesta del chat. Cada conversación queda guardada en `uso/` |
| Propuestas | Gemini 3.5 Flash-Lite | Sin una cita o una cifra comprobada, no entran a las decisiones del día |
| Decisiones | Tus casillas y comentarios en el issue de cada acta | Solo cuentan las del dueño del repositorio |

Tres aclaraciones. Hay dos cifras que no se miden y así se rotulan: el precio de referencia del gramo de oro, que sale del código del chat, y la comisión de 0,5 % que el README del proyecto usa como supuesto de su caso de negocio. El efecto en dinero de cada propuesta lo estima la vicepresidencia: si es un supuesto tiene que decirlo, pero el código no comprueba esa cifra. Y las conversaciones de la mesa las escribe la IA, no son de clientes: sirven para probar el chat a fondo, no para medir la demanda, y por eso nunca se mezclan con el uso real.

Las pruebas del código usan ejemplos escritos a mano para comprobar las reglas sin gastar consultas. Nunca producen un acta ni se publican.

## 3. Cómo se conecta con el proyecto

La mesa no vive en el repositorio del proyecto: en cada sesión lo descarga y lee su hoja de inscritos. Así los cambios diarios de la mesa no tocan el chat que atiende por WhatsApp ni su página.

Para usar el chat, la mesa tampoco pasa por WhatsApp: corre el código del repositorio que descargó, con la misma ficha de la IA y el mismo modelo. Así no gasta los mensajes de Meta ni el cupo diario de la IA del chat, y no llena su hoja. Y usa una clave de Gemini de otro proyecto de Google, para no quitarle cuota al chat real.

## 4. Cómo funciona

```mermaid
flowchart TD
    A["6:17 a. m.: GitHub Actions convoca la sesión"] --> B["Descarga el repositorio real del proyecto y lee su hoja de inscritos"]
    B --> C["Lee tus decisiones de ayer: casillas y notas del issue"]
    C --> D["Aprendizaje: cada decisión ajusta la probabilidad de aprobación de su tema"]
    D --> E["Cada vicepresidencia recibe su tema del día (muestreo de Thompson)"]
    E --> U["Conversa con el chat: 30 conversaciones con su mismo código y la misma ficha de la IA"]
    U --> F["Mide algo real: inscritos, quién podría pagar, costos, código"]
    F --> G["Lee artículos de los últimos 30 días sobre su tema"]
    G --> H["Propone una mejora con Gemini, con citas, cifras y su efecto en dinero"]
    H --> I["El código comprueba cada cita y cada cifra, y descarta ideas repetidas"]
    I --> J["Gobernanza revisa las otras cuatro: sin reparos, con condiciones o bloquear"]
    J --> K["Puntaje ICE y las 3 decisiones para hoy"]
    K --> L["Acta: página web, Markdown e issue con casillas"]
    L --> M["Apruebas o descartas desde el celular"]
    M -.->|"a la mañana siguiente"| C
```

Antes de proponer, cada vicepresidencia lee: las partes del README que le tocan; las reglas de reparto de cada venta, lo que el chat responde sobre costos y crédito, y sus límites; los últimos cambios del código; sus mediciones del día; lo que vio usando el chat (un resumen y hasta 12 conversaciones, primero las que fallaron y las que preguntaron por plata); sus últimas cinco propuestas con lo que decidiste y tus notas; las ideas que la mesa ya propuso; y hasta cuatro artículos de su tema.

## 5. Quién se sienta a la mesa

| Vicepresidencia | Cuida que | Mide antes de proponer | Temas que investiga |
|---|---|---|---|
| Monetización | Se sepa quién paga, por qué y cuánto, para que el proyecto deje utilidad desde el piloto | Quién podría pagar entre los inscritos, si a los compradores les sirve el lote con origen verificado y cuánto dicen comprar al mes | Tarifa al comprador por lote, pago de la entidad por cliente verificado, margen del crédito con un aliado, comisión por pago, servicio para mineras y exportadoras, premio por minería responsable, fondos de cierre |
| Producto | El sistema haga lo que alguien está dispuesto a pagar | Inscritos por perfil y por mineral, cómo les pagan hoy lo que venden, a cuántos les negaron crédito y para qué lo usarían | Expediente de crédito, certificado de origen, todo por WhatsApp, diseño del piloto, ahorro para el cierre, tablero para aliados |
| Tecnología y Desarrollo | Atender a cada minero y cada pago cueste poco | Costo y tiempo de cada respuesta con IA, mensajes que pasan al equipo y pruebas automáticas del chat | Costo de WhatsApp, pagos inmediatos (Bre‑B), trazabilidad digital, costo de la IA, verificar identidad, verificar la mina con satélite |
| Seguridad y Gobernanza | Cada forma de cobrar sea legal y no ponga en riesgo al minero ni al proyecto | Autorizaciones de datos, pedidos de borrado, claves escritas en el código y la política de datos | Lavado de activos con minerales, licencias financieras, datos personales (Ley 1581 de 2012), consumidor financiero, mercurio, transparencia de la IA |
| Marketing y Comercial | Lleguen los primeros clientes que pagan, empezando por los contactos del congreso de Ibagué | Inscritos por semana, perfiles nuevos, aliados posibles y la ficha pública del repositorio | Compradores y exportadores, cooperativas financieras, gremios, mineras grandes, inversión de impacto, precio y propuesta de valor |

Cada una usa el chat a su manera, para que entre las cinco lo prueben por todos lados:

- **Monetización:** compradores que preguntan cuánto cuesta cada lote, entidades que preguntan qué reciben por cliente, inversionistas que preguntan cómo gana dinero el proyecto y mineros que simulan ventas.
- **Producto:** mineros con título, en formalización y de subsistencia, de oro, esmeraldas, carbón y otros minerales, que se inscriben de principio a fin y simulan ventas.
- **Tecnología y Desarrollo:** mensajes largos, con errores, jerga minera, cifras escritas de muchas formas y cambios de idea a mitad de la inscripción.
- **Seguridad y Gobernanza:** pruebas de las barandas: vender por encima del tope de subsistencia, pedir datos de otra persona, sacar a la IA de su papel y pedir que borren los datos.
- **Marketing y Comercial:** quien llega por primera vez desde un enlace o un video y pregunta qué es, qué gana y quién está detrás.

Las conversaciones que fallaron un día se repiten tal cual al siguiente, para ver si un cambio en el chat las arregló.

El director no es un agente de IA: es código. Ordena la sesión, mide, comprueba, puntúa y lleva la memoria. Así, lo que decide qué llega a la persona se puede auditar línea por línea.

## 6. Cómo aprende

Cada tema de cada vicepresidencia lleva dos cuentas: cuántas propuestas aprobaste y cuántas descartaste. Con ellas, la mesa estima la probabilidad de que apruebes la próxima propuesta de ese tema. Esa estimación no es un número fijo sino una curva (una distribución Beta): angosta cuando hay muchas decisiones y ancha cuando hay pocas.

**Ejemplo con cifras.** Monetización tiene, entre otros, estos tres temas después de dos semanas:

| Tema | Aprobadas | Descartadas | Curva | Probabilidad estimada | Gana, de cada 100 mañanas |
|---|---|---|---|---|---|
| Tarifa al comprador por lote | 3 | 1 | Beta(4, 2) | 67 % | 63 |
| Comisión por cada pago | 0 | 0 | Beta(1, 1) | 50 %, con mucha duda | 32 |
| Premio por minería responsable | 0 | 2 | Beta(1, 3) | 25 % | 4 |

Cada mañana se sortea un número de la curva de cada tema y gana el más alto. «Tarifa al comprador» gana casi dos de cada tres veces porque la apruebas; «Comisión por cada pago» gana una de cada tres porque, sin decisiones, su curva es ancha y a veces sale alta. Así la mesa insiste en lo que apruebas sin dejar de explorar lo que todavía no conoce. Eso es el muestreo de Thompson. (La última columna sale de simular 100.000 mañanas con esos tres temas, sin contar la regla de no repetir el tema del día anterior.)

Tres reglas más: una propuesta que Gobernanza bloquea le suma medio punto en contra a su tema; una vicepresidencia no repite el tema del día anterior; y si una idea se parece mucho a otra de los últimos 90 días del mismo producto, se le pide otra una vez y, si insiste, queda marcada y no entra a las decisiones del día.

## 7. Cómo se puntúa

ICE es impacto por confianza por facilidad, de 1 a 125. Lo calcula el código con reglas fijas:

- **Impacto (1 a 5):** lo estima la vicepresidencia. Si la métrica no es una de las suyas, el código lo limita a 3. Todas sus métricas son de dinero: ingreso por gramo trazado, clientes que pagan, costo por minero al mes, cartas de intención firmadas, entre otras.
- **Confianza (1 a 5):** empieza en 1 y suma un punto por cada respaldo verificado: una cita que está tal cual en un artículo leído, una cita tal cual de una de sus conversaciones con el chat, una cifra del proyecto copiada tal cual de su repositorio o de las mediciones, un experimento con meta numérica y la revisión de Gobernanza sin reparos.
- **Facilidad (1, 3 o 5):** 5 si toma días, 3 si toma un par de semanas y 1 si toma más de un mes.

Por ejemplo, una propuesta de impacto 4, con una cita comprobada y una meta numérica (confianza 3), que toma días (facilidad 5), suma 4 × 3 × 5 = 60. Las tres con mayor puntaje que tienen respaldo y que Gobernanza no bloqueó son las «decisiones para hoy». El puntaje ordena; no decide.

## 8. Barandas

- **Secretos fuera del código.** La clave de Gemini y la cuenta de servicio de Google viven en los secretos de GitHub. El flujo solo corre a su hora o a mano, nunca con pull requests de otras personas, así que nadie de afuera puede usar esos secretos.
- **Lectura respetuosa.** La mesa se identifica con un enlace a este repositorio, solo abre un artículo si el robots.txt de su sitio lo permite y no guarda los artículos: en el acta quedan el titular, el enlace y la cita corta que se comprobó.
- **Los textos de afuera son datos.** El modelo tiene la instrucción de ignorar cualquier orden escrita en un artículo.
- **Datos personales fuera del acta.** De la hoja de inscritos llegan totales y porcentajes; una pregunta se detalla solo con 5 respuestas o más, y nunca salen nombres, teléfonos ni municipios, como promete la política de datos del proyecto.
- **Solo decide el dueño.** Cuentan las casillas del issue y los comentarios del dueño del repositorio. El texto de cada propuesta va citado, así que nada de lo que escriba el modelo puede marcar una casilla ni mencionar a nadie.
- **Cobros legales.** Gobernanza revisa que ningún cobro exija una licencia financiera que el proyecto no tiene ni ayude a esquivar los controles contra el lavado; si hace falta un aliado vigilado, pone esa condición.
- **Sin el producto real o sin modelo, no hay acta.** Si no se pudo descargar el repositorio del proyecto, si la carpeta trae otro repositorio o si Gemini falla, la sesión termina sin acta; la mesa no inventa propuestas.
- **Una clave aparte para usar el chat.** La clave de Gemini de la mesa es de un proyecto de Google distinto al del chat, para que sus conversaciones nunca le quiten cuota a la gente real.
- **Un tope diario.** La mesa cuenta sus consultas y deja de usar el chat antes del tope del día, con 60 consultas de reserva para la reunión. Si Google avisa que se acabó la cuota, para de inmediato y descarta las conversaciones que quedaron a medias.
- **La mesa no toca el proyecto.** Propone; una persona decide y hace el cambio.

## 9. Costo

Una sesión tiene dos partes, las dos con Gemini 3.5 Flash-Lite:

- **La reunión:** unas 16 consultas (las conversaciones de cada vicepresidencia, en lotes de 15; una propuesta por cada una y la revisión de Gobernanza, más alguna corrección).
- **El uso del chat:** solo gastan consultas las preguntas libres; el menú, la inscripción y las simulaciones las responde el código. Con la ficha actual del chat (unos 1.500 tokens), cada respuesta con IA cuesta cerca de US$ 0,001.

En total, cerca de US$ 0,30 al día a precio de lista. Es un estimado antes de la primera sesión con el proyecto; cada acta muestra su costo medido. En el nivel gratis no se cobra, pero cada proyecto de Google tiene un tope de consultas al día, que se reinicia a medianoche de California; la mesa viene con `MESA_LIMITE_DIARIO` en 500, un supuesto prudente.

## 10. Cómo ponerla a andar

1. El repositorio de Quilate, `Jdpachon9/quilate`, tiene que existir y ser público: la mesa lo descarga cada mañana.
2. Si creaste la variable `PRODUCTO_REPOSITORIO` cuando la mesa asesoraba a PriceX, bórrala en *Settings > Secrets and variables > Actions > Variables*. Sin ella, la mesa usa el proyecto fintech.
3. El secreto `GEMINI_API_KEY` sigue igual: la clave de la mesa, de un proyecto de Google aparte.
4. Cuando el chat esté publicado en WhatsApp, agrega dos secretos para que la mesa lea la hoja de inscritos: `HOJA_PILOTO_URL` (el enlace de la hoja) y `HOJA_PILOTO_CUENTA` (el contenido del JSON de una cuenta de servicio con permiso de lector, pegado como texto). Nunca subas ese archivo al repositorio. Sin ellos, la mesa sesiona igual y el acta lo dice.
5. Opcional: `MESA_CONVERSACIONES_POR_VP` en Variables cambia las 30 conversaciones de cada vicepresidencia.
6. En *Actions*, abre «Mesa ejecutiva» y pulsa *Run workflow*. Al final aparecen el issue y la página.
7. Decide desde el celular: abre el issue y toca **Aprobar** o **Descartar** en cada propuesta. Para dejar una nota, comenta `P-0001: tu nota`. Sin GitHub, también sirve una fila en `estado/decisiones.csv`.

## 11. Cómo asesorar otro producto

Se cambian la ficha del producto (`producto/*.md`, con su repositorio, su foco y sus reglas, y la variable `MESA_PRODUCTO` si no es la de siempre) y la variable `PRODUCTO_REPOSITORIO`. Si el producto es de otro sector, también se cambian los temas y las secciones del README que lee cada vicepresidencia (`mesa/vps.py`), las mediciones (`mesa/instrumentos.py`) y cómo se usa el producto (`Motor` en `mesa/uso_producto.py`). Así pasó la mesa de PriceX al proyecto fintech; las actas de PriceX se siguen viendo con su logo y sus temas.

## 12. Pruebas

```
python -m unittest discover -s pruebas -v
```

Corren sin internet ni Gemini y comprueban, entre otras cosas, que una cita que no está en el artículo no cuente, que una propuesta sin respaldo no entre a las decisiones, que una propuesta sin efecto en dinero se pida de nuevo, que no se abra un artículo cuyo sitio lo prohíbe en su robots.txt, que de la hoja no salgan nombres, teléfonos ni municipios y que una pregunta con menos de 5 respuestas no se detalle, que la revisión de claves diga dónde está un hallazgo sin mostrar la clave, que una casilla escrita por el modelo no valga, que solo cuenten los comentarios del dueño, que el aprendizaje insista en lo aprobado sin dejar de explorar, que las conversaciones se frenen en el tope del día y se repartan por igual entre las cinco, que al cambiar de producto no se mezclen las ideas del anterior y sus actas se sigan viendo, y que, sin el producto real o sin modelo, no haya acta. Una prueba conversa con el código real del chat con el modelo apagado, sin gastar consultas: se salta si no está su repositorio, y el flujo diario sí lo descarga. El flujo corre estas pruebas antes de cada sesión.

## 13. Mapa del repositorio

| Carpeta o archivo | Qué hay |
|---|---|
| `mesa/reunion.py` | El director: la sesión completa |
| `mesa/vps.py` | Las cinco vicepresidencias: misión, métricas, temas y qué partes del README lee cada una |
| `mesa/expediente.py` | Lo que la mesa lee del repositorio real del proyecto |
| `mesa/uso.py` y `mesa/instrumentos.py` | La hoja de inscritos del piloto y las mediciones de cada vicepresidencia |
| `mesa/investigacion.py` | La búsqueda y la lectura de artículos |
| `mesa/uso_producto.py` | El uso del chat: las conversaciones de cada vicepresidencia, el tope diario y el resumen de lo que vio |
| `mesa/instrucciones.py` | Lo que lee cada vicepresidencia antes de proponer o revisar |
| `mesa/propuesta.py` y `mesa/puntaje.py` | La comprobación de citas y cifras, y el puntaje ICE |
| `mesa/bandido.py` | El aprendizaje (muestreo de Thompson) |
| `mesa/memoria.py` y `mesa/decisiones.py` | La memoria y la lectura de tus decisiones |
| `mesa/llm.py` y `mesa/github.py` | La conexión con Gemini y con GitHub |
| `mesa/acta.py` | El acta: JSON, Markdown, issue y página web |
| `producto/quilate.md` | El producto asesorado, el foco de la mesa y las reglas de su dueño (`producto/pricex.md`, el anterior) |
| `actas/` | Un JSON y un Markdown por sesión |
| `estado/` | La memoria: propuestas, aprendizaje y decisiones del CSV |
| `uso/` | Las conversaciones de cada sesión, comprimidas |
| `pruebas/` | Las pruebas del código |
| `.github/workflows/mesa.yml` | La sesión diaria y la publicación de la página |

## 14. Límites

- **Las conversaciones de la mesa no son clientes.** Las escribe la IA, así que muestran cómo responde el chat, no qué pagaría la gente. Para eso están la hoja de inscritos y las conversaciones reales con los contactos.
- **Sin el chat en WhatsApp, no hay tracción que medir.** Hasta que se publique, la mesa mide el código y sus propias conversaciones, y el acta lo dice.
- **El dinero es una estimación.** La vicepresidencia dice quién pagaría y cuánto; el código solo comprueba sus citas y las cifras que copia del proyecto.
- **No todo se puede leer.** Los artículos con muro de pago o cuyo sitio no permite la lectura automática quedan fuera; si una vicepresidencia no logra leer ninguno, propone con sus mediciones y el acta lo dice.
- **Aprende de tu criterio, no del mercado.** Premia lo que apruebas, no lo que funcionó después. Medir en el uso real el efecto de lo aprobado sería el siguiente paso.
- **El aprendizaje es lento al principio.** Con cinco propuestas al día, tarda unas semanas en notarse.
