# Red de Ayuda

Sistema de Optimización para la Distribución de Ayudas Humanitarias.

Proyecto final de Análisis y Diseño de Algoritmos II. El sistema ayuda a planificar el envío de distintos tipos de ayuda desde centros de acopio hacia zonas afectadas, según sus demandas, prioridades, rutas y costos.

## Integrantes

- Karen Sofía López
- Karen Vanessa Gómez
- Miguel Ángel Uribe

## Ejecutar en Windows

Abre la carpeta `ProyectoFinalADAII` en Visual Studio Code y ejecuta estos comandos desde la terminal de PowerShell del proyecto. Se recomienda Python 3.11 con `pip` y Tkinter.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Si usas Python 3.11 de Microsoft Store y el lanzador `py` no lo reconoce, usa `python3.11 -m venv .venv`. En Visual Studio Code, abre **Python: Select Interpreter** y selecciona `.venv\Scripts\python.exe` antes de ejecutar `main.py` con **Run Python File**.

La aplicación abre en **Inicio**. Puedes administrar **Centros de almacenamiento**, **Tipos de ayuda**, **Inventarios**, **Prioridades**, **Zonas afectadas**, **Demandas** y **Rutas**. **Salir** y el cierre de la ventana comprueban si hay cambios sin guardar.

En Inicio, el resumen distingue los centros activos de los inactivos y las rutas no bloqueadas de las bloqueadas. Una ruta no bloqueada puede seguir limitada por el estado del centro, la capacidad o las incompatibilidades. La indicación de datos válidos se calcula con la misma validación del guardado. **Guardar escenario** se habilita al crear o cargar un escenario.

Los iconos lineales y la caja de Red de Ayuda son diseños propios incluidos en `recursos/`. Pillow carga los PNG desde esa carpeta. Si falta un icono, el control conserva su etiqueta. En Windows la aplicación solicita al sistema la barra de título oscura y utiliza `red_de_ayuda.ico` como icono de ventana.

## Gestionar escenarios

1. Pulsa **Cargar archivo JSON** y elige `datos/escenario_ejemplo.json`. El panel muestra el nombre del escenario, su estado, **2 centros, 3 zonas, 2 tipos de ayuda y 5 rutas**, con una ruta bloqueada. Puedes navegar por el menú y regresar a Inicio para consultar el mismo escenario.
2. Pulsa **Guardar escenario** y elige un nombre distinto, por ejemplo `escenario_copia.json`. El archivo se guarda en UTF-8, con indentación de dos espacios. Al cargar la copia, debes ver el mismo nombre de escenario y los mismos conteos.
3. Pulsa **Nuevo escenario** para crear un borrador con las listas vacías. Si hay un escenario abierto, la ventana pide confirmación. Puedes registrar centros y tipos de ayuda en el borrador.

En **Inicio**, usa **Editar nombre** junto al título del escenario. Se puede cambiar en borradores y escenarios cargados. **Guardar cambios** recorta espacios al principio y al final y aplica el nombre en memoria. **Cancelar** conserva el anterior. El nombre interno se guarda dentro del JSON. El nombre del archivo se elige por separado en **Guardar escenario**.

La carga y el guardado de escenarios operativos usan la misma validación. Un borrador incompleto se queda en memoria. Si cancelas el diálogo o si la operación falla, el escenario abierto se conserva.

Para que un escenario sea operativo, debe tener un nombre y al menos un centro, un tipo de ayuda, una prioridad y una zona con una prioridad registrada. Todos los registros deben cumplir el esquema y referenciar entidades existentes. La lista de rutas puede estar vacía. El inventario y la demanda pueden estar vacíos o en cero.

Antes de reemplazar o cerrar un borrador o un escenario modificado, el programa ofrece guardar, descartar o cancelar. Si el guardado falla o se cancela, puedes seguir trabajando. **Ejecutar optimización** se habilita cuando el escenario supera la validación. El motor construye el modelo y muestra los resultados dentro de Inicio. El botón queda deshabilitado durante el cálculo y vuelve a habilitarse si el escenario sigue siendo válido. Editar o reemplazar el escenario retira el resultado anterior.

## Estructura del proyecto

| Archivo o carpeta | Función |
|---|---|
| `main.py` | Inicia la aplicación. |
| `interfaz/` | Ventana principal, Inicio, componentes comunes y los siete paneles de administración. |
| `logica/escenario.py` | Crea escenarios y coordina la validación de su estructura y relaciones. |
| `logica/archivos_json.py` | Carga, detecta claves repetidas y guarda mediante un archivo temporal. |
| `logica/validaciones.py` | Comprueba campos, textos, números, booleanos, listas, identificadores y cantidades. |
| `logica/centros.py`, `logica/ayudas.py` | Validan sus registros, ejecutan altas, ediciones y bajas y protegen las referencias. |
| `logica/inventarios.py`, `logica/prioridades.py` | Validan y administran existencias, reservas y prioridades. |
| `logica/zonas.py` | Valida, registra, edita y elimina zonas, con protección para demandas y rutas. |
| `logica/demandas.py` | Administra la cantidad solicitada por zona y tipo de ayuda. |
| `logica/rutas.py` | Valida y administra las rutas, sus conexiones y sus incompatibilidades. |
| `optimizacion/` | Construye el modelo MILP dinámico y lo resuelve en dos etapas con SciPy/HiGHS. |
| [`documentacion/informe.md`](documentacion/informe.md) | Informe técnico editable con los 17 apartados del proyecto. |
| `requirements.txt` | Declara CustomTkinter y Pillow para la interfaz, y NumPy y SciPy para la optimización con HiGHS. |
| `.gitignore` | Excluye entornos, cachés, configuración personal y archivos locales. En `datos/`, solo admite los cuatro JSON oficiales. |
| `datos/` | Ejemplo de desarrollo y tres instancias definitivas para las pruebas experimentales. |
| `recursos/` | Imágenes e iconos que se resuelven respecto a la carpeta del proyecto. |
| `pruebas/` | Pruebas de lógica sin interfaz gráfica. |

La interfaz usa los módulos de dominio. `archivos_json.py` llama a la validación completa de `escenario.py`, que reutiliza las reglas particulares y generales. Los módulos de dominio operan sobre el diccionario del escenario en memoria.

## Formato del escenario JSON

El escenario es un diccionario con exactamente seis campos obligatorios. `nombre` es un texto no vacío. `tipos_ayuda`, `prioridades`, `centros` y `zonas` son listas de diccionarios con al menos un elemento cada una. `rutas` también es una lista de diccionarios y puede estar vacía. Cada registro tiene un `id` de texto no vacío, único dentro de su lista.

| Lista | Campos obligatorios de cada registro, además de `id` | Campos opcionales |
|---|---|---|
| `tipos_ayuda` | `nombre` y `unidad` como textos no vacíos, `indivisible` booleano y `factor_carga` numérico positivo. | — |
| `prioridades` | `nombre` como texto no vacío y `peso` numérico positivo. | — |
| `centros` | `nombre` como texto no vacío, `activo` booleano, `capacidad_despacho` numérica no negativa e `inventario` como diccionario de cantidades. | `reservas`, diccionario de cantidades que por defecto está vacío. |
| `zonas` | `nombre` como texto no vacío, `poblacion` entera no negativa, `prioridad` como ID de una prioridad registrada y `demanda` como diccionario de cantidades. | — |
| `rutas` | `origen` como ID de centro, `destino` como ID de zona, `bloqueada` booleano, `capacidad` y `costo_unitario` numéricos no negativos. | `ayudas_incompatibles`, lista de IDs de ayuda que por defecto está vacía. |

- Los números son finitos y los booleanos no cuentan como números. Inventario, reservas y demanda son diccionarios con los IDs de ayuda como claves. Las cantidades son no negativas y deben ser enteras para ayudas indivisibles. Los diccionarios de inventario y demanda son obligatorios, aunque pueden estar vacíos.
- Una reserva positiva requiere que la ayuda tenga un inventario registrado en el mismo centro. Por compatibilidad, una reserva explícita de cero sin inventario se conserva al cargar y guardar. La tabla la distingue de una existencia registrada en cero. Inventarios registra la existencia antes de asignar su reserva.
- Se rechazan las claves JSON repetidas y los campos desconocidos. En los objetos de cantidades, cada clave debe coincidir con un tipo de ayuda registrado.
- Solo puede existir una ruta por combinación de centro y zona, esté bloqueada o no.
- Cada ID de ayuda puede aparecer una sola vez en la lista de incompatibilidades de una ruta.
- El factor de carga convierte una unidad de cada ayuda a una unidad común. En el ejemplo, un kit consume 5 unidades de carga y un litro consume 1. Las capacidades de despacho y de transporte se expresan en esa unidad. El costo unitario de la ruta se expresa en pesos colombianos (COP) por unidad común de carga transportada.
- Se aceptan escenarios con demanda mayor que el inventario, rutas bloqueadas o zonas sin rutas. El modelo calculará la demanda que queda sin atender.

En [`datos/escenario_ejemplo.json`](datos/escenario_ejemplo.json), la ruta `r5` conecta el centro `c2` con la zona `z1`. La zona usa la prioridad `critica` y declara sus necesidades con los IDs `mercado` y `agua` de `tipos_ayuda`. El centro usa esos mismos IDs para su inventario. Aunque `r5` figura como no bloqueada, su lista de incompatibilidades incluye `mercado`.

## Decisiones de modelamiento

Las decisiones siguientes se aplican en el modelo implementado y deben ser conocidas por todo el equipo para la sustentación.

- **Restricciones adicionales.** Mantener la reserva mínima de inventario e impedir que los tipos incompatibles viajen por determinadas rutas. Por ahora las zonas se modelarán sin restricciones particulares adicionales. La validación rechaza el campo `restricciones` por zona.
- **Unidades y divisibilidad.** Cada tipo conserva su unidad, su factor de carga y su condición divisible o indivisible. El factor interviene en capacidades y costos. La población es descriptiva y no modifica las demandas ni los pesos de prioridad.
- **Función objetivo.** Optimizar en dos etapas. Primero maximizar la cobertura ponderada por prioridades. Después minimizar el costo de transporte conservando ese óptimo dentro de las tolerancias numéricas del solver.
- **Implementación.** Programación lineal entera mixta (MILP), con SciPy/HiGHS. Las cantidades son continuas para ayudas divisibles y enteras para indivisibles. El modelo se construye desde el JSON sin IDs ni tamaños fijos en el código.

### Cobertura de necesidades

| Indicador | Cálculo acordado |
|---|---|
| Necesidad (zona y tipo de ayuda) | Cantidad recibida dividida por su demanda positiva. |
| Zona | Promedio de las coberturas de sus tipos de ayuda con demanda positiva. Cada tipo tiene igual importancia dentro de la zona. |
| Global | Promedio de las coberturas de las zonas con demanda positiva. |
| Ponderada | Suma de cada cobertura de zona multiplicada por su peso, dividida por la suma de los pesos de las zonas consideradas. |
| Tipo de ayuda | Total recibido de ese tipo dividido por su demanda total, si es positiva. |

Las demandas en cero y las zonas sin demanda positiva quedan fuera de los promedios. Una demanda positiva con cero recibido sí participa y aporta cobertura cero. Los cocientes se calculan dentro de cada tipo de ayuda para evitar sumar cantidades de unidades distintas.

Si el escenario carece de demandas positivas, el solver devuelve un plan sin envíos, conserva el inventario y reporta costo cero y coberturas **No aplica**.

### Contrato de integración

**Entrada.** La firma es `resolver_escenario(escenario)`. Recibe el diccionario con el [esquema anterior](#formato-del-escenario-json), preparado por los formularios o cargado desde JSON. El punto de entrada valida el diccionario antes de construir el modelo. La optimización no consulta la interfaz ni modifica el escenario original. Para el modelo, una cantidad ausente de inventario, reserva o demanda equivale a cero. En la administración se conserva la diferencia entre una clave ausente y una registrada en cero.

```python
from logica.escenario import crear_escenario, validar_escenario
from logica.archivos_json import cargar_escenario, guardar_escenario
from optimizacion.modelo import construir_modelo
from optimizacion.solver import resolver_escenario
```

`crear_escenario()` devuelve un borrador. `cargar_escenario(ruta_archivo)` devuelve el diccionario validado. `guardar_escenario(escenario, ruta_archivo)` valida antes de escribir. `validar_escenario(escenario)` comprueba los datos sin mutarlos y lanza `ValueError` para datos inválidos. `resolver_escenario()` valida la entrada, ejecuta las dos etapas de optimización e interpreta la solución.

**Salida.** Un diccionario con las siguientes claves. Los IDs son `str`. Las cantidades (`int` para ayudas indivisibles, `int` o `float` para divisibles) se expresan en la unidad original de cada ayuda. Las capacidades de entrada se expresan en UC. Las coberturas son proporciones entre 0 y 1. La interfaz puede mostrarlas como porcentajes y presentar `None` como **No aplica** cuando existe un plan pero el indicador carece de denominador.

| Clave | Tipo y contenido cuando hay un plan |
|---|---|
| `estado` | `str`, con uno de los estados indicados abajo. |
| `envios` | `list[dict]` de envíos positivos. Cada fila contiene `id_ruta`, `id_centro`, `id_zona`, `id_ayuda` y `cantidad`. Los envíos por centro se agregan por centro y tipo de ayuda. |
| `recepciones` | `dict[id_zona, dict[id_ayuda, cantidad]]`, total recibido en el destino. |
| `demanda_atendida`, `demanda_no_atendida` | Cada una es un `dict[id_zona, dict[id_ayuda, cantidad]]`. |
| `inventario_restante` | `dict[id_centro, dict[id_ayuda, cantidad]]`, incluye las unidades que quedaron como reserva. |
| `rutas_utilizadas` | `list[str]` de IDs de ruta sin repetir, con al menos un envío positivo. |
| `cobertura_global`, `cobertura_ponderada` | Cada una es `float` o `None`. |
| `cobertura_por_zona`, `cobertura_por_ayuda` | Cada una es un diccionario de ID a `float` o `None`, según el indicador aplicable. |
| `costo_total` | `int` o `float`, en COP. Es el valor del segundo objetivo. |
| `tiempo_solucion` | `float` en segundos para las etapas de resolución ejecutadas, o `None` si no está disponible. |
| `numero_variables`, `numero_restricciones` | Cada una es `int` o `None` si no está disponible. |

El valor del primer objetivo se refleja en `cobertura_ponderada` cuando aplica. Los diccionarios de cantidades de un plan incluyen ceros explícitos por entidad y ayuda. Los estados de resultado son `optima` (optimalidad demostrada), `factible` (plan válido sin optimalidad demostrada), `infactible` (imposibilidad demostrada), `no_acotada` y `sin_solucion` (por ejemplo, se alcanzó un límite sin hallar un plan ni probar infactibilidad). La interfaz muestra un aviso si hay un error de ejecución. Cuando la segunda etapa no devuelve un plan, se conserva el de la primera como `factible`. Solo se declara `optima` si se demuestra la optimalidad de todas las etapas lexicográficas aplicables dentro de la tolerancia acordada. Los estados sin plan válido usan `None` en los campos del plan y sus indicadores. Un plan válido con cero envíos usa listas vacías y cantidades en cero donde corresponda.

La implementación entrega esta estructura desde `resolver_escenario()`. La interfaz presenta el estado, las coberturas, el costo, el tiempo, el tamaño del modelo, los envíos, la demanda pendiente y el inventario restante. Los importes se muestran en COP con formato colombiano, por ejemplo `$2.975,50`. Los datos y cálculos conservan sus valores numéricos.

## Etapas y distribución del trabajo

1. **Base del proyecto.** Estructura y ventana principal.
2. **Integrante 1.** Base completada con escenarios JSON, validaciones, los siete paneles de entrada, las tres instancias definitivas y el borrador técnico. Entrega la propuesta de integración para revisión grupal.
3. **Integrante 2.** Revisa y sustenta `optimizacion/modelo.py` y `optimizacion/solver.py`, que implementan el MILP con SciPy/HiGHS, y explica la instancia reducida de Branch and Bound. El equipo debe conocer las restricciones y la función objetivo para defender el modelo.
4. **Integrante 3.** Revisa la interfaz de resultados, ejecuta las instancias de prueba y actualiza las mediciones en el informe cuando cambie el equipo o la versión del solver. La revisión final del informe es grupal.

## Centros de almacenamiento

Abre o crea un escenario en Inicio y entra en **Centros de almacenamiento**. **Agregar** registra un identificador único, nombre, capacidad de despacho en unidades de carga y estado activo o inactivo. Selecciona una fila para **Editar** o **Eliminar**. El identificador queda fijo y la edición conserva los inventarios y reservas.

Un centro con rutas, inventario o reservas puede desactivarse. Para eliminarlo hay que retirar primero los datos asociados.

## Tipos de ayuda

El selector de unidad es de solo lectura. Elige una unidad habitual o **Otra unidad** para escribir o editar una personalizada. Las unidades existentes se conservan al editar otros campos. Una ayuda divisible admite decimales y una indivisible requiere enteros. Para cambiar a indivisible, corrige primero las cantidades almacenadas en formato decimal. El cambio de unidad se bloquea mientras haya cantidades positivas. Cambiar el factor afecta al futuro cálculo de capacidades y conserva las cantidades registradas.

Antes de eliminar una ayuda, retira sus referencias en inventarios, reservas, demandas e incompatibilidades de rutas. Esto incluye referencias con cantidad cero.

## Inventarios y reservas mínimas

Registra primero un centro y un tipo de ayuda. En **Inventarios**, elige ambos registros y escribe la existencia y la reserva mínima. Puedes registrar existencias en un centro inactivo. La búsqueda filtra por nombre o ID de centro o ayuda. La columna **Tras la reserva** muestra la diferencia entre ambas cantidades antes de considerar límites de despacho y transporte.

Al agregar, el selector de ayudas muestra las que aún no tienen inventario para el centro elegido. Un inventario en cero cuenta como registrado. Si todas las combinaciones están registradas, usa **Editar**.

En ayudas divisibles puedes usar coma o punto decimal. Para ayudas indivisibles, ingresa `1` en el formulario y usa `1` en el JSON. Valores como `1.0` se almacenan como decimales y se rechazan para estas ayudas. Una existencia registrada en cero sigue siendo un registro. Al editar, permanecen fijos el centro y el tipo de ayuda. Al eliminar, se retiran también los datos de su reserva.

## Prioridades

Al agregar una prioridad, el selector muestra las referencias **Crítica**, **Alta**, **Media** o **Baja** cuyos ID aún no estén registrados (PDF §3.4). Sus pesos sugeridos son 4, 3, 2 y 1. Ajusta el peso si hace falta. Con **Otra prioridad** puedes registrar un ID, nombre y peso propios. Los borradores se crean sin prioridades precargadas. Los pesos deben ser positivos y finitos y pueden ser decimales.

Al editar el nombre o el peso se conservan el ID y las referencias de las zonas. Antes de eliminar una prioridad en uso, asigna otra a las zonas que indica el aviso. Un peso mayor aumenta la importancia de la zona en el futuro modelo. La atención también depende de las existencias y demás restricciones.

## Zonas afectadas

Registra un ID único, nombre, población estimada entera no negativa y una prioridad existente. El selector muestra ID, nombre y peso. Si el escenario aún no tiene prioridades, créalas primero en **Prioridades**. El total de población supone que las zonas o grupos registrados no se solapan. Los indicadores de demanda cuentan únicamente cantidades positivas por tipo de ayuda, sin sumar cantidades de unidades distintas.

Una zona nueva comienza con demanda vacía. Editar la zona conserva su demanda y sus rutas. Antes de eliminarla, retira sus rutas y los registros de demanda asociados, incluidos los que tienen cantidad cero.

## Demandas

Selecciona una zona y un tipo de ayuda para registrar una cantidad en la unidad indicada. Puedes registrar cantidades que superen las existencias y demandas de zonas sin rutas. Una cantidad registrada en cero conserva la referencia y se distingue de un registro ausente. Al editar se mantienen fijos la zona y el tipo de ayuda. Las cantidades deben ser no negativas, finitas y estar almacenadas como enteros para ayudas indivisibles.

Al agregar, el selector de ayudas muestra las que aún no tienen demanda registrada en la zona elegida. Si todas las combinaciones están registradas, usa **Editar**.

## Rutas

Al agregar, se ofrecen los centros con destinos disponibles. Elige una zona que aún no tenga una conexión con ese centro. Una ruta bloqueada también cuenta como conexión existente. El ID, el origen y el destino se mantienen fijos al editar. Configura la capacidad en unidades comunes de carga (UC). Introduce el costo unitario en COP por UC transportada, por ejemplo `2550` o `2975,50`, sin símbolo monetario ni separadores de miles. La tabla los muestra como `$2.550` y `$2.975,50`. El JSON guarda el costo como número. Al seleccionar una fila se muestran los nombres de sus ayudas incompatibles.

Puedes registrar una ruta desde un centro inactivo y admitir capacidad cero. Marca **Ruta bloqueada** para impedir cualquier envío por ella en el futuro modelo. Las casillas de incompatibilidad solo restringen los tipos marcados y se conservan al bloquear la ruta. Una ruta no bloqueada todavía está sujeta al estado del centro, la capacidad y las incompatibilidades. Al eliminar una ruta se conservan sus centros, zonas y ayudas.

Las operaciones de registro, edición y eliminación actualizan el escenario en memoria. Usa **Guardar escenario** en Inicio para escribir el JSON operativo.

## Construir un escenario manualmente

1. En **Inicio**, crea un escenario y dale un nombre con **Editar nombre**.
2. Registra **Tipos de ayuda**, **Prioridades** y **Centros de almacenamiento**.
3. Registra **Zonas afectadas** con sus prioridades y completa **Inventarios**, incluidas las reservas mínimas.
4. Registra las **Demandas** por zona y tipo de ayuda. Configura las **Rutas** con su capacidad, costo, bloqueo e incompatibilidades.
5. Vuelve a **Inicio**, revisa la validación y pulsa **Guardar escenario**.

## Instancias definitivas

Los datos son fijos y representan emergencias ficticias para uso académico. Para abrir una instancia, pulsa **Cargar archivo JSON** en **Inicio** y elige uno de estos archivos de `datos/`.

| Archivo | Emergencia ficticia | Centros (activos/inactivos) | Zonas | Tipos | Rutas | Bloqueadas |
|---|---|---:|---:|---:|---:|---:|
| [`instancia_pequena.json`](datos/instancia_pequena.json) | Inundaciones en Ribera Azul | 3 (3/0) | 5 | 3 | 11 | 2 |
| [`instancia_mediana.json`](datos/instancia_mediana.json) | Sismo en Valle de Piedra | 5 (4/1) | 10 | 5 | 26 | 4 |
| [`instancia_grande.json`](datos/instancia_grande.json) | Incendios forestales en Sierra del Mirlo | 8 (6/2) | 20 | 6 | 65 | 9 |

Las tres instancias incluyen prioridades variadas, escasez de inventario, reservas mínimas y rutas con incompatibilidades. `escenario_ejemplo.json` se conserva como ejemplo de desarrollo. Las mediciones de referencia se conservan en el apartado 14 del [informe técnico](documentacion/informe.md#14-resultados-experimentales).

## Pruebas de lógica

Desde la raíz del proyecto, ejecuta con tu intérprete:

```powershell
python -m unittest discover -s pruebas -v
```

En el entorno virtual de Windows también puedes ejecutar:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pruebas -v
```

La suite contiene 47 pruebas en `pruebas/` y se ejecuta con `.\.venv\Scripts\python.exe -m unittest discover -s pruebas -v`.
