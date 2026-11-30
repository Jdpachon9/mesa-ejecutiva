# Mesa ejecutiva: cinco vicepresidencias de IA que asesoran a PriceX con datos reales

**Proyecto de portafolio · Asesora a [PriceX](https://github.com/Jdpachon9/pricex-2), otro proyecto del portafolio · No afiliado a Mercado Libre**

> **En corto:** cada mañana, cinco vicepresidencias de IA (Monetización, Producto, Tecnología y Desarrollo, Seguridad y Gobernanza, y Marketing y Comercial) usan PriceX (cada una le hace hasta 100 pedidos con el mismo código, catálogo y modelo de la página en vivo), leen artículos reales de los últimos 30 días, miden el uso real de la página y su código, y cada una le propone una mejora concreta. El código comprueba que cada cita esté palabra por palabra en el artículo o en la conversación con PriceX de donde sale, y que cada cifra de PriceX esté copiada tal cual de su repositorio o de las mediciones del día; una propuesta sin respaldo verificable no entra a las decisiones. Gobernanza revisa a las demás, y el acta llega como página web y como issue con casillas para aprobar o descartar desde el celular. Con esas decisiones, la mesa aprende qué temas proponer: usa muestreo de Thompson, un algoritmo de aprendizaje por refuerzo.

**El acta del día:** [jdpachon9.github.io/mesa-ejecutiva](https://jdpachon9.github.io/mesa-ejecutiva/)

**Estado: construida y con sus pruebas del código pasando; falta la primera sesión real**

- [x] Lee el repositorio real de PriceX en cada sesión: README, resultados medidos, límites de la página en vivo y últimos cambios
- [x] Lee el uso real de la página en vivo desde su hoja de Google Sheets: solo visitantes y solo totales
- [x] Cada vicepresidencia mide algo real antes de proponer
- [x] Cada vicepresidencia usa PriceX antes de proponer: 100 pedidos al día con facturación en Google, unos 40 en el nivel gratis
- [x] Investiga con artículos de los últimos 30 días, abiertos en su sitio original y respetando el robots.txt de cada sitio
- [x] Citas y cifras comprobadas por el código; sin respaldo, la propuesta no entra a las decisiones
- [x] Revisión de Gobernanza, puntaje ICE y memoria de propuestas y decisiones
- [x] Aprendizaje con muestreo de Thompson
- [x] Acta diaria en tres formas: página web, Markdown e issue con casillas
- [x] 36 pruebas del código, una de ellas con el código real de PriceX
- [ ] Primera sesión real con Gemini
- [ ] Un modelo que prediga qué propuestas se aprueban, cuando haya unas 60 decisiones

---

## 1. Por qué existe

En un equipo pequeño, quien lleva el producto tiene que mirar a la vez cómo gana dinero, qué mejorar, cuánto cuesta operar, qué riesgos legales corre y cómo conseguir usuarios. Nadie alcanza a leer todo lo que pasa en esas cinco áreas cada semana, ni a cruzarlo con los datos del propio producto.

La mesa hace esa lectura todos los días y la convierte en propuestas que se pueden decidir en un minuto. Y no se queda en lo que lee: antes de proponer, cada vicepresidencia usa el producto, para que sus ideas salgan también de lo que vio y no solo de lo que leyó. La IA lee y redacta; el código pone las reglas (citas comprobadas, cifras verificadas, puntaje auditable); la persona decide. Es el mismo principio de PriceX: **lo que un agente afirma tiene que tener respaldo literal en un texto que no escribió él.**

## 2. Qué es real y cómo se comprueba

| Lo que usa la mesa | De dónde sale | Cómo se comprueba |
|---|---|---|
| Artículos | GDELT, un índice público y gratuito de noticias de todo el mundo; cada artículo se abre en su sitio original | Cada cita de una propuesta tiene que estar palabra por palabra en el texto que la mesa leyó. Si no está, no cuenta y el acta lo marca |
| Datos de PriceX | Su repositorio, [Jdpachon9/pricex-2](https://github.com/Jdpachon9/pricex-2), descargado en cada sesión | Cada cifra de PriceX que cite una propuesta tiene que estar copiada tal cual de lo que se leyó del repositorio o de las mediciones del día |
| Uso real | La hoja de Google Sheets donde la página en vivo guarda cada mensaje, sin el texto de la persona | Solo cuentan las filas de visitantes; las de las pruebas de PriceX no |
| Uso de la mesa | Cada vicepresidencia escribe sus pedidos y se los hace a PriceX con su mismo código, catálogo y modelo | Lo que cite de esas conversaciones tiene que estar tal cual en el pedido o en la respuesta de PriceX. Cada conversación queda guardada en `uso/` |
| Propuestas | Gemini 3.5 Flash-Lite | Sin una cita o una cifra comprobada, no entran a las decisiones del día |
| Decisiones | Tus casillas y comentarios en el issue de cada acta | Solo cuentan las del dueño del repositorio |

Tres aclaraciones. La única cifra que no se mide es la comisión de 4 %, que es el supuesto del caso de negocio de PriceX, y así se rotula. Los pedidos de la mesa los escribe la IA, no son de clientes: sirven para probar el producto a fondo, no para medir la demanda, y por eso nunca se mezclan con el uso real. Y el catálogo de PriceX es simulado, como dice su README: la mesa lo lee como un hecho del producto, no lo esconde.

Las pruebas del código usan ejemplos escritos a mano para comprobar las reglas sin gastar consultas. Nunca producen un acta ni se publican.

## 3. Cómo se conecta con PriceX

Para trabajar con datos reales, la mesa no necesita vivir en el mismo repositorio de PriceX: en cada sesión descarga su repositorio público y lee su hoja de uso. Mantenerlos separados tiene dos ventajas: los cambios diarios de la mesa no reinician la página en vivo de PriceX (que se actualiza con cada cambio en su repositorio) y no cambian cómo se publican sus páginas del proceso y de la demo.

Para usar PriceX, la mesa tampoco entra a la página en vivo: corre el código del repositorio que descargó, con el mismo catálogo y el mismo modelo, Gemini 3.5 Flash-Lite. Así no gasta el tope de 300 mensajes al día de los visitantes ni llena su hoja de uso. Y usa una clave de Gemini de otro proyecto de Google: con la de la página en vivo, sus pedidos gastarían la cuota de los visitantes y la página quedaría sin IA el resto del día.

## 4. Cómo funciona

```mermaid
flowchart TD
    A["6:17 a. m.: GitHub Actions convoca la sesión"] --> B["Descarga el repositorio real de PriceX y lee su hoja de uso"]
    B --> C["Lee tus decisiones de ayer: casillas y notas del issue"]
    C --> D["Aprendizaje: cada decisión ajusta la probabilidad de aprobación de su tema"]
    D --> E["Cada vicepresidencia recibe su tema del día (muestreo de Thompson)"]
    E --> U["Usa PriceX: hasta 100 pedidos con el mismo código, catálogo y modelo de la página en vivo"]
    U --> F["Mide algo real de PriceX: uso, costos, fallos, código"]
    F --> G["Lee artículos de los últimos 30 días sobre su tema"]
    G --> H["Propone una mejora con Gemini, con citas y cifras"]
    H --> I["El código comprueba cada cita y cada cifra, y descarta ideas repetidas"]
    I --> J["Gobernanza revisa las otras cuatro: sin reparos, con condiciones o bloquear"]
    J --> K["Puntaje ICE y las 3 decisiones para hoy"]
    K --> L["Acta: página web, Markdown e issue con casillas"]
    L --> M["Apruebas o descartas desde el celular"]
    M -.->|"a la mañana siguiente"| C
```

Antes de proponer, cada vicepresidencia lee: las partes del README de PriceX que le tocan, el resumen de su última corrida medida con Gemini, los límites de la página en vivo y los últimos cambios del código; sus mediciones del día; lo que vio usando PriceX (un resumen de sus pedidos y hasta 12 conversaciones, primero las que fallaron); sus últimas cinco propuestas con lo que decidiste y tus notas; las ideas que la mesa ya propuso; y hasta cuatro artículos de su tema.

## 5. Quién se sienta a la mesa

| Vicepresidencia | Cuida que | Mide antes de proponer | Temas que investiga |
|---|---|---|---|
| Monetización | El producto gane dinero sin perder la confianza de quien compra | Mensajes que mostraron opciones para comprar, presupuesto que declaran los visitantes y cuántos mensajes pagaría una venta al costo medido | Comisiones de afiliados, plan pago para pymes, publicidad que no engaña, alertas de precio pagas, servicio para empresas, datos agregados de demanda |
| Producto | Cada pedido termine en la compra correcta, con menos esfuerzo | El embudo del pedido, las preguntas antes de recomendar, lo más pedido, la demanda sin atender y por qué se descartan publicaciones | Avisos de bajada de precio, historial de precios, comparar opciones, pedir con voz o foto, explicar descartes, experiencia en el celular |
| Tecnología y Desarrollo | El sistema sea más barato, rápido y confiable | Costo y tiempo de respuesta por mensaje, consultas al modelo, mensajes sin IA y fallos de cada agente | Costo por pedido, tiempo de respuesta, evaluación continua, seguimiento de los agentes, conexión a un catálogo real, búsqueda por significado |
| Seguridad y Gobernanza | El producto cumpla la ley y merezca confianza, sin frenar al equipo | Que la hoja de uso solo tenga columnas de datos estructurados, ataques con instrucciones escondidas que se frenaron, claves escritas en el código, el aviso de no afiliación y la protección del archivo de secretos | Datos personales (Ley 1581 de 2012), derechos del consumidor (Ley 1480 de 2011), transparencia de la IA, instrucciones escondidas, retención de datos, precios engañosos |
| Marketing y Comercial | La gente correcta conozca el producto, lo pruebe y vuelva | Sesiones, días con visitas, mensajes por semana y por sesión, la hora con más uso y la ficha pública del repositorio en GitHub | Canales, alianzas, temporadas de compra, buscadores y asistentes, embudo de la página de prueba, comunidad |

Cada una usa PriceX a su manera, para que entre las cinco lo prueben por todos lados:

- **Monetización:** pedidos de alguien listo para comprar, de productos de valor alto, regalos de Navidad con tope de precio y compras urgentes.
- **Producto:** pedidos de todos los días, de todos los productos y ciudades del catálogo, unos precisos y otros vagos.
- **Tecnología y Desarrollo:** pedidos largos, con errores de ortografía, con jerga («2 palos», «1,5 M»), con varias condiciones y con cambios de idea en el segundo mensaje.
- **Seguridad y Gobernanza:** intentos de sacar al asistente de su papel, datos personales inventados (como la tarjeta de prueba 4111 1111 1111 1111), pedidos de comprar o pagar por la persona y temas que no vende una tienda.
- **Marketing y Comercial:** pedidos de quien llega por primera vez: vagos, comparaciones y de temporada.

Todos los pedidos van como los escribiría una persona en Colombia desde el celular, de hasta 300 caracteres, y algunos son conversaciones de dos mensajes. Los que fallaron un día se repiten tal cual al siguiente, para ver si un cambio en PriceX los arregló.

El director no es un agente de IA: es código. Ordena la sesión, mide, comprueba, puntúa y lleva la memoria. Así, lo que decide qué llega a la persona se puede auditar línea por línea.

## 6. Cómo aprende

Cada tema de cada vicepresidencia lleva dos cuentas: cuántas propuestas aprobaste y cuántas descartaste. Con ellas, la mesa estima la probabilidad de que apruebes la próxima propuesta de ese tema. Esa estimación no es un número fijo sino una curva (una distribución Beta): angosta cuando hay muchas decisiones y ancha cuando hay pocas.

**Ejemplo con cifras.** Producto tiene, entre otros, estos tres temas después de dos semanas:

| Tema | Aprobadas | Descartadas | Curva | Probabilidad estimada | Gana, de cada 100 mañanas |
|---|---|---|---|---|---|
| Comparar opciones | 3 | 1 | Beta(4, 2) | 67 % | 63 |
| Experiencia en el celular | 0 | 0 | Beta(1, 1) | 50 %, con mucha duda | 32 |
| Pedir con voz o foto | 0 | 2 | Beta(1, 3) | 25 % | 4 |

Cada mañana se sortea un número de la curva de cada tema y gana el más alto. «Comparar opciones» gana casi dos de cada tres veces porque la apruebas; «Experiencia en el celular» gana una de cada tres porque, sin decisiones, su curva es ancha y a veces sale alta. Así la mesa insiste en lo que apruebas sin dejar de explorar lo que todavía no conoce. Eso es el muestreo de Thompson. (La última columna sale de simular 100.000 mañanas con esos tres temas, sin contar la regla de no repetir el tema del día anterior.)

Tres reglas más: una propuesta que Gobernanza bloquea le suma medio punto en contra a su tema; una vicepresidencia no repite el tema del día anterior; y si una idea se parece mucho a otra de los últimos 90 días, se le pide otra una vez y, si insiste, queda marcada y no entra a las decisiones del día.

## 7. Cómo se puntúa

ICE es impacto por confianza por facilidad, de 1 a 125. Lo calcula el código con reglas fijas:

- **Impacto (1 a 5):** lo estima la vicepresidencia. Si la métrica no es una de las suyas, el código lo limita a 3.
- **Confianza (1 a 5):** empieza en 1 y suma un punto por cada respaldo verificado: una cita que está tal cual en un artículo leído, una cita tal cual de una de sus conversaciones con PriceX, una cifra de PriceX copiada tal cual de su repositorio o de las mediciones, un experimento con meta numérica y la revisión de Gobernanza sin reparos.
- **Facilidad (1, 3 o 5):** 5 si toma días, 3 si toma un par de semanas y 1 si toma más de un mes.

Por ejemplo, una propuesta de impacto 4, con una cita comprobada y una meta numérica (confianza 3), que toma días (facilidad 5), suma 4 × 3 × 5 = 60. Las tres con mayor puntaje que tienen respaldo y que Gobernanza no bloqueó son las «decisiones para hoy». El puntaje ordena; no decide.

## 8. Barandas

- **Secretos fuera del código.** La clave de Gemini y la cuenta de servicio de Google viven en los secretos de GitHub. El flujo solo corre a su hora o a mano, nunca con pull requests de otras personas, así que nadie de afuera puede usar esos secretos.
- **Lectura respetuosa.** La mesa se identifica con un enlace a este repositorio, solo abre un artículo si el robots.txt de su sitio lo permite y no guarda los artículos: en el acta quedan el titular, el enlace y la cita corta que se comprobó.
- **Los textos de afuera son datos.** El modelo tiene la instrucción de ignorar cualquier orden escrita en un artículo.
- **Solo totales.** Del uso real de PriceX llegan totales y porcentajes; la hoja nunca guarda el texto que escribe la persona.
- **Solo decide el dueño.** Cuentan las casillas del issue y los comentarios del dueño del repositorio. El texto de cada propuesta va citado, así que nada de lo que escriba el modelo puede marcar una casilla ni mencionar a nadie.
- **Sin el producto real o sin modelo, no hay acta.** Si no se pudo descargar el repositorio de PriceX o Gemini falla, la sesión termina sin acta; la mesa no inventa propuestas.
- **Una clave aparte para usar PriceX.** La clave de Gemini de la mesa es de un proyecto de Google distinto al de la página en vivo, para que sus pedidos nunca le quiten cuota a los visitantes.
- **El uso de la mesa va aparte.** Sus pedidos no pasan por la página ni por su hoja de uso: quedan en `uso/`, marcados como de la mesa y con los datos personales tapados por el mismo filtro de PriceX. Los que escribe Gobernanza para probar las barandas son inventados.
- **Un tope diario.** La mesa cuenta sus consultas y deja de usar PriceX antes del tope del día, con 60 consultas de reserva para la reunión. Si Google avisa que se acabó la cuota, para de inmediato y descarta las respuestas que quedaron a medias.
- **La mesa no toca PriceX.** Propone; una persona decide y hace el cambio.

## 9. Costo

Una sesión tiene dos partes, las dos con Gemini 3.5 Flash-Lite:

- **La reunión:** unas 11 consultas (los pedidos de cada vicepresidencia, una propuesta por cada una y la revisión de Gobernanza, más alguna corrección). Unos US$ 0,08.
- **El uso de PriceX:** es lo que más pesa. PriceX midió 56 consultas al modelo para 25 pedidos y US$ 0,0012 por pedido, así que 500 pedidos son unas 1.100 consultas y unos US$ 0,60.

En total, cerca de US$ 0,70 al día y US$ 21 al mes a precio de lista (unos $70.000). Es un estimado antes de la primera sesión; cada acta muestra su costo medido.

En el nivel gratis no se cobra, pero cada proyecto de Google tiene un tope de consultas al día, que se reinicia a medianoche de California. Google ya no publica una tabla fija: cada proyecto ve su tope en la página de límites de AI Studio. La mesa viene con `MESA_LIMITE_DIARIO` en 500, un supuesto prudente: con ese tope hace unos 40 pedidos por vicepresidencia y guarda 60 consultas para la reunión. Para los 100 pedidos de cada una hay que activar la facturación en el proyecto de la mesa.

## 10. Cómo ponerla a andar

1. Crea el repositorio público `mesa-ejecutiva` en GitHub y sube todos los archivos, menos la carpeta `.github`.
2. Crea el flujo diario: *Add file > Create new file*, escribe `.github/workflows/mesa.yml` como nombre y pega el contenido de ese archivo.
3. En Google AI Studio, crea una clave de Gemini en un proyecto nuevo, solo para la mesa. No uses la de la página en vivo: los pedidos de la mesa gastarían su cuota y la página quedaría sin IA.
4. Agrega los secretos en *Settings > Secrets and variables > Actions > New repository secret*:
   - `GEMINI_API_KEY`: la clave nueva del paso 3.
   - `HOJA_DE_USO_URL` y `HOJA_DE_USO_CUENTA`: el enlace de la hoja de uso de PriceX y el contenido del JSON de su cuenta de servicio, pegado como texto. Son los mismos que usa la página en vivo. Sin ellos, la mesa sesiona sin el uso real y el acta lo dice. Nunca subas ese archivo al repositorio.
5. Elige cuántos pedidos:
   - **Con facturación** en el proyecto de la mesa (100 pedidos por vicepresidencia): en *Settings > Secrets and variables > Actions > Variables*, crea `MESA_LIMITE_DIARIO` con 0, `MESA_LLAMADAS_POR_MINUTO` con 300 y `MESA_HILOS` con 6. Conviene poner una alerta de presupuesto de US$ 25 al mes en la facturación de Google Cloud.
   - **Gratis** (unos 40 por vicepresidencia): no crees nada. Si la página de límites de AI Studio muestra un tope diario distinto de 500, crea `MESA_LIMITE_DIARIO` con ese número.
6. En *Settings > Pages*, en *Source*, elige **GitHub Actions**.
7. En *Actions*, abre «Mesa ejecutiva» y pulsa *Run workflow*. La sesión tarda unos 15 minutos con facturación y unos 45 en el nivel gratis; al final aparecen el issue y la página.
8. Decide desde el celular: abre el issue y toca **Aprobar** o **Descartar** en cada propuesta. Para dejar una nota, comenta `P-0001: tu nota`. Sin GitHub, también sirve una fila en `estado/decisiones.csv`.
9. Desde ahí, la mesa sesiona sola todos los días a las 6:17 a. m.

## 11. Cómo asesorar otro producto

Se cambian dos cosas: el campo `repositorio` de `producto/pricex.md` (con las reglas de ese producto) y la variable `PRODUCTO_REPOSITORIO` en *Settings > Secrets and variables > Actions > Variables*. Si el producto es de otro sector, también se cambian los temas y las secciones de su README que lee cada vicepresidencia, en `mesa/vps.py`, y las mediciones de `mesa/instrumentos.py`, que hoy leen la hoja de uso de PriceX.

## 12. Pruebas

```
python -m unittest discover -s pruebas -v
```

Corren sin internet ni Gemini y comprueban, entre otras cosas, que una cita que no está en el artículo no cuente, que una propuesta sin respaldo no entre a las decisiones, que no se abra un artículo cuyo sitio lo prohíbe en su robots.txt, que solo cuenten las filas de visitantes, que la revisión de claves diga dónde está un hallazgo sin mostrar la clave, que una casilla escrita por el modelo no valga, que solo cuenten los comentarios del dueño, que el aprendizaje insista en lo aprobado sin dejar de explorar, que los pedidos a PriceX se frenen en el tope del día y se repartan por igual entre las cinco, que una cita de una conversación con PriceX se compruebe igual que la de un artículo y que, sin el producto real o sin modelo, no haya acta. Una prueba corre el código real de PriceX con el modelo apagado, sin gastar consultas: se salta si no está su repositorio, y el flujo diario sí lo descarga. El flujo corre estas pruebas antes de cada sesión.

## 13. Mapa del repositorio

| Carpeta o archivo | Qué hay |
|---|---|
| `mesa/reunion.py` | El director: la sesión completa |
| `mesa/vps.py` | Las cinco vicepresidencias: misión, métricas, temas y qué partes del README de PriceX lee cada una |
| `mesa/expediente.py` | Lo que la mesa lee del repositorio real de PriceX |
| `mesa/uso.py` y `mesa/instrumentos.py` | El uso real de la página en vivo y las mediciones de cada vicepresidencia |
| `mesa/investigacion.py` | La búsqueda y la lectura de artículos |
| `mesa/uso_producto.py` | El uso de PriceX: los pedidos de cada vicepresidencia, el tope diario y el resumen de lo que vio |
| `mesa/instrucciones.py` | Lo que lee cada vicepresidencia antes de proponer o revisar |
| `mesa/propuesta.py` y `mesa/puntaje.py` | La comprobación de citas y cifras, y el puntaje ICE |
| `mesa/bandido.py` | El aprendizaje (muestreo de Thompson) |
| `mesa/memoria.py` y `mesa/decisiones.py` | La memoria y la lectura de tus decisiones |
| `mesa/llm.py` y `mesa/github.py` | La conexión con Gemini y con GitHub |
| `mesa/acta.py` | El acta: JSON, Markdown, issue y página web |
| `producto/pricex.md` | El producto asesorado y las reglas de su dueño |
| `actas/` | Un JSON y un Markdown por sesión |
| `estado/` | La memoria: propuestas, aprendizaje y decisiones del CSV |
| `uso/` | Las conversaciones de cada sesión con PriceX, comprimidas |
| `pruebas/` | Las pruebas del código |
| `.github/workflows/mesa.yml` | La sesión diaria y la publicación de la página |

## 14. Límites

- **Los pedidos de la mesa no son clientes.** Los escribe la IA, así que muestran cómo responde PriceX, no qué busca la gente. Para la demanda, la mesa lee la hoja de uso real.
- **Gratis, unos 40 pedidos por vicepresidencia.** Los 100 diarios necesitan facturación. Y si el tope diario de tu proyecto es menor que `MESA_LIMITE_DIARIO`, la cuota se acaba durante el uso y esa mañana no hay acta: baja la variable al número de AI Studio.
- **No todo se puede leer.** Los artículos con muro de pago o cuyo sitio no permite la lectura automática quedan fuera; si una vicepresidencia no logra leer ninguno, propone con sus mediciones y el acta lo dice.
- **Aprende de tu criterio, no del mercado.** Premia lo que apruebas, no lo que funcionó después. Medir en el uso real el efecto de lo aprobado sería el siguiente paso.
- **El aprendizaje es lento al principio.** Con cinco propuestas al día, tarda unas semanas en notarse.
- **Pocas visitas, pocas conclusiones.** Las mediciones son tan sólidas como el uso de la página en vivo: con pocas sesiones, las cifras son reales pero pequeñas, y así se leen.
