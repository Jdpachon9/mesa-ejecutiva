# Mesa ejecutiva

Cinco agentes de IA con cargo de vicepresidente se «reúnen» cada mañana para pensar cómo puede ganar plata [Quilate](https://github.com/Jdpachon9/quilate), mi fintech para mineros. Son los de Monetización, Producto, Tecnología, Seguridad y Gobernanza, y Marketing.

[Ver el acta más reciente](https://jdpachon9.github.io/mesa-ejecutiva/)

Empezó asesorando a PriceX y desde el 7 de diciembre de 2026 trabaja para Quilate.

## Qué hace cada mañana

Un flujo de GitHub Actions descarga el repositorio de Quilate. Cada vicepresidencia conversa con el chat como lo haría un minero, un comprador o un banco (30 conversaciones cada una), busca noticias recientes sobre su tema y propone una mejora diciendo quién pagaría o qué costo baja. Gobernanza revisa las otras cuatro, sobre todo que el cobro sea legal.

El acta sale como página y como issue con casillas, para aprobar o descartar desde el celular.

## Para que no se inventen cosas

La IA redacta, pero un programa verifica que cada cita esté palabra por palabra en el artículo o en la conversación de donde dice que salió, y que las cifras del proyecto sean las del repositorio. Si no, la propuesta no entra.

Lo que sí queda sin verificar es cuánta plata dejaría cada idea: eso es una estimación. Y las conversaciones con el chat las escribe la IA, no son clientes, así que sirven para probarlo y no para medir demanda.

## Cómo aprende

Lleva la cuenta de qué temas se aprueban y cuáles se descartan, y con eso escoge de qué hablar al día siguiente, sin dejar de probar temas nuevos. El método se llama muestreo de Thompson.

Las propuestas se ordenan multiplicando impacto, confianza y facilidad. La confianza sube con cada dato que el programa logra comprobar.

## Para correrla

Necesita el secreto `GEMINI_API_KEY` y se puede lanzar a mano desde Actions. Si se quiere que lea la hoja de inscritos del piloto, también `HOJA_PILOTO_URL` y `HOJA_PILOTO_CUENTA`. De esa hoja solo salen totales, nunca nombres ni teléfonos.

```bash
python -m unittest discover -s pruebas
```

El código está en `mesa/` (la sesión completa en `reunion.py`), las actas en `actas/` y lo que va aprendiendo en `estado/`.

El código lo escribió la IA. La idea y el foco en cómo monetizar son míos.
