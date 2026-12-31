<p><a href="https://juandavidpachonmoya.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="marca/jd-linea-claro.svg"><img src="marca/jd-linea.svg" alt="Juan David Pachón Moya" height="32"></picture></a></p>

# Mesa ejecutiva

Seis agentes de inteligencia artificial, cada uno con el rol de vicepresidente de un área, revisan todos los días sus propias fuentes especializadas y preparan un informe ejecutivo sobre la IA aplicada a los negocios. Cuatro siguen un sector: financiero, industria, logística y mercadeo; los otros dos cubren tecnología y estrategia. El informe se publica todos los días como una edición numerada, con forma de periódico y hasta tres páginas, que se puede leer y descargar en línea.

[Leer la edición de hoy](https://juandavidpachonmoya.com/mesa/)

<a href="https://juandavidpachonmoya.com/mesa/"><img src="https://jdpachon9.github.io/mesa-ejecutiva/portada.webp" alt="Portada de la edición más reciente" width="460"></a>

## Cómo trabaja

1. Cada vicepresidencia lee sus fuentes (unos 60 feeds RSS de medios especializados) y conserva las notas sobre IA que no hayan aparecido en informes anteriores. Prefiere las publicadas en las últimas 30 horas y, en temporadas de pocas noticias, consulta hasta una semana atrás.
2. Gemini evalúa esas candidatas desde la perspectiva del área y elige hasta dos.
3. El programa abre el artículo completo de cada noticia elegida, si el sitio lo permite, y Gemini lo resume: titular, hecho, implicación para las empresas y la cifra más reveladora.
4. Un editor escribe el resumen ejecutivo, elige la noticia que abre la edición y la desarrolla.
5. El programa pasa los montos a pesos colombianos, arma la edición, la ajusta a tres páginas y la publica junto con el archivo de las anteriores.

## Vicepresidencias y fuentes

| Vicepresidencia | Qué sigue | Algunas de sus fuentes |
|---|---|---|
| Sector financiero | Banca, seguros, pagos, crédito y fintech | American Banker, Banking Dive, Finextra, PYMNTS, Insurance Journal, La República, Valora Analitik |
| Industria y operaciones | Manufactura, energía, construcción y procesos | Manufacturing Dive, Utility Dive, IndustryWeek, IEEE Spectrum, MIT News |
| Logística y cadena de suministro | Transporte, bodegas, inventarios y comercio exterior | Supply Chain Dive, FreightWaves, The Loadstar, DC Velocity, SupplyChainBrain |
| Mercadeo y ventas | Publicidad, búsqueda, comercio y servicio al cliente | Marketing Dive, Retail Dive, Digiday, MarTech, AdExchanger |
| Tecnología y producto | Modelos, plataformas y herramientas que una empresa puede adoptar | MIT Technology Review, OpenAI, Google, The Verge, Ars Technica, Xataka |
| Estrategia y riesgo | Inversión, modelos de negocio, regulación, seguridad e incidentes | TechCrunch, McKinsey & Company, CIO Dive, Cybersecurity Dive, La República |

La lista completa está en [`mesa/fuentes.py`](mesa/fuentes.py). En los medios generales solo cuentan las notas que tratan de inteligencia artificial.

## Control de calidad

El modelo redacta, pero el código verifica antes de publicar:

- Solo se aceptan noticias que estaban en la lista entregada al modelo. Los enlaces, autores y fechas provienen del feed, nunca del texto generado.
- Toda cifra del informe debe aparecer en la noticia original, también las que se destacan en «Cifras del día». Si no aparece, se solicita una corrección; si el error persiste, la noticia queda por fuera.
- La escala y la moneda de cada monto deben ser las de la noticia: el error más frecuente es leer *billion* (mil millones) como un billón. Solo entonces el programa lo convierte a pesos con la TRM que certifica la Superintendencia Financiera y, para otras monedas, con los tipos de referencia del Banco Central Europeo. El valor en dólares queda entre paréntesis y cada edición indica la tasa.
- Si el modelo no responde, el informe se publica de todos modos con los titulares originales de cada área.
- Una noticia publicada no se repite durante las tres semanas siguientes, aunque la cubran otros medios.

El resumen del editor y la implicación que acompaña cada noticia son análisis, no datos verificados, y así se indica en cada edición.

## Formato

La primera página reúne el resumen ejecutivo, la noticia principal y las cifras del día; las siguientes llevan las noticias por área y las referencias. Cada edición tiene fecha, número y el logotipo del autor como marca de agua en todas las páginas.

- Las citas y las referencias siguen las normas APA, séptima edición: autor y año en el texto, orden alfabético y sangría francesa.
- El texto va en 11 puntos. Si el contenido supera las tres páginas, el programa reduce la letra de forma gradual, nunca por debajo de 10 puntos; si aun así no cabe, retira primero la segunda noticia de las áreas con más material. Cuando la última página quedaría casi vacía, el informe sale en dos.
- El PDF se imprime con Chrome a partir de la misma página que se lee en línea. Si el navegador no está disponible, el informe se genera en un formato APA convencional, de modo que siempre hay edición.

Cada edición se guarda en [`informes/`](informes) en tres versiones: los datos (`.json`), el texto (`.md`) y el PDF. La página publica, además, dos listas (`ediciones.json` y `archivo.json`) que otros sitios pueden consultar.

## Puesta en marcha

El flujo de GitHub Actions se programa cada hora, porque el servicio suele iniciar estas tareas con mucho retraso. La edición cierra la noche anterior, como en un periódico: desde las 6 p. m. de Colombia, la primera ejecución prepara la del día siguiente y las demás terminan al comprobar que ya existe. El sitio la muestra cuando empieza el día. También puede lanzarse manualmente desde la pestaña *Actions*. Solo necesita un secreto del repositorio, `GEMINI_API_KEY`, con la clave de la API de Gemini; la variable opcional `MESA_MODELO` permite cambiar de modelo.

Cada ejecución hace entre 14 y 20 consultas al modelo.

```bash
pip install -r requirements.txt
python -m unittest discover -s pruebas    # pruebas sin conexión: feeds, artículos y modelo simulados
python -m mesa.informe_diario              # prepara la edición del día
python -m mesa.sitio                       # rehace la página con las ediciones guardadas
python -m mesa.edicion 2026-12-28          # vuelve a imprimir una edición a partir de su archivo
```

## Antecedentes

La primera versión de la mesa (noviembre y diciembre de 2026) asesoraba a PriceX y luego a Quilate: los agentes conversaban con el chat del producto, investigaban noticias y proponían mejoras para votar. Publicaba actas diarias, pero nunca las enviaba por correo, de modo que sus resultados no llegaban a quien debía decidir. Esa versión se conserva en la rama [`v1-quilate`](https://github.com/Jdpachon9/mesa-ejecutiva/tree/v1-quilate).

El código se desarrolló con asistencia de inteligencia artificial. El planteamiento, la selección de fuentes y los criterios de calidad son de mi autoría.
