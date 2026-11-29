# Informe técnico | Red de Ayuda

**Sistema de Optimización para la Distribución de Ayudas Humanitarias**  
Proyecto final de Análisis y Diseño de Algoritmos II

Borrador grupal basado en el apartado 16 del enunciado del proyecto final. Los apartados pendientes se completarán durante la integración.

## 1. Descripción del problema

Una operación humanitaria debe distribuir ayudas desde centros de almacenamiento hacia zonas afectadas. Los centros pueden tener inventario y capacidad limitados. Las zonas presentan necesidades de distintos tipos y prioridades. Las rutas disponibles condicionan qué cantidades pueden transportarse y a qué costo.

Red de Ayuda permite registrar, cargar y validar escenarios de distribución. La optimización prevista buscará maximizar la cobertura ponderada de las necesidades y, una vez alcanzado ese óptimo, reducir el costo del transporte.

## 2. Supuestos realizados

- Se trabaja con un escenario estático de distribución. La ubicación de centros y zonas, las existencias, las demandas y los datos de transporte se mantienen fijos durante cada resolución.
- Existe como máximo una ruta registrada por combinación de centro de origen y zona de destino.
- Cada tipo de ayuda conserva una unidad de medida, un factor de carga positivo y su condición divisible o indivisible.
- Las capacidades de despacho y de transporte usan unidades comunes de carga. El costo unitario se expresa en pesos colombianos por unidad común de carga transportada.
- La reserva mínima de inventario y la incompatibilidad entre ayudas y rutas son las dos restricciones adicionales acordadas. Por ahora se modelarán las zonas sin otras restricciones particulares. La validación rechaza campos desconocidos, incluido `restricciones` en una zona.
- El sistema admite demanda superior al inventario, incluso en zonas sin rutas. La diferencia entre lo solicitado y lo recibido podrá quedar sin atender.
- La población afectada es descriptiva y no multiplica las demandas ni los pesos. El total que muestra la interfaz supone que las zonas o grupos no se solapan.
- Los tipos con demanda positiva tienen la misma importancia dentro de cada zona. Los indicadores de cobertura excluyen las demandas en cero y las zonas sin demanda positiva.

En la formulación pendiente del integrante 2, los centros inactivos no podrán enviar ayudas y se excluirán las rutas bloqueadas o inexistentes. Las cantidades recibidas no podrán superar sus demandas y las reservas mínimas deberán mantenerse en los centros.

Cuando no existan demandas positivas, la solución prevista conservará los inventarios, tendrá costo de transporte cero y registrará todas las coberturas como **No aplica**.

## 3. Definición de conjuntos e índices

El JSON identifica centros, zonas, tipos de ayuda, prioridades y rutas mediante ID. Cada ruta referencia su centro de origen y zona de destino. Cada zona referencia una prioridad. Inventarios, reservas y demandas se indexan por ID del tipo de ayuda dentro de su centro o zona.

**Pendiente — integrante 2.** Formalizar los conjuntos, subíndices y combinaciones que participan en el modelo.

## 4. Parámetros

| Entidad en el escenario | Datos de entrada | Unidad o significado |
|---|---|---|
| Escenario | Nombre | Identificación interna. El nombre del archivo JSON se elige por separado. |
| Centro | ID, nombre, estado activo, capacidad de despacho, inventario y reservas mínimas por tipo | Capacidad en unidades comunes de carga. Inventario y reserva en la unidad de cada ayuda. |
| Tipo de ayuda | ID, nombre, unidad, factor de carga y condición divisible o indivisible | El factor indica cuánta carga consume una unidad de esa ayuda. |
| Zona | ID, nombre, población afectada, prioridad asignada y demanda por tipo | Población en personas. Demanda en la unidad de cada ayuda. |
| Prioridad | ID, nombre y peso positivo | Importancia relativa de la zona en la cobertura ponderada. |
| Ruta | ID, centro de origen, zona de destino, estado de bloqueo, capacidad, costo unitario e incompatibilidades | Capacidad en unidades comunes de carga. Costo en COP por unidad común de carga transportada. |

Los formularios conservan como registros las cantidades ingresadas en cero, incluidas sus referencias. Para el modelo, una clave de cantidad ausente equivale a cero. El inventario y la demanda deben estar presentes como diccionarios, aunque pueden estar vacíos. Las reservas y la lista de incompatibilidades son opcionales en el JSON.

**Pendiente — integrante 2.** Definir los símbolos y precisar cuáles parámetros intervienen en cada ecuación.

## 5. Variables de decisión

Se prevén variables de cantidad enviada por ruta y tipo de ayuda. Serán continuas para ayudas divisibles y enteras para ayudas indivisibles.

**Pendiente — integrante 2.** Fijar la notación, los dominios completos y cualquier variable auxiliar necesaria.

## 6. Función objetivo

La estrategia aprobada para presentar al equipo es lexicográfica. Primero se maximiza la cobertura ponderada por prioridades. Después se minimiza el costo de transporte manteniendo la cobertura óptima dentro de las tolerancias numéricas del solver.

La cobertura de una necesidad es la razón entre la cantidad recibida y su demanda positiva. La cobertura de una zona promedia dichas razones entre sus tipos con demanda positiva. La cobertura global promedia los valores de las zonas que tienen al menos una demanda positiva. Para la cobertura ponderada, cada cobertura de zona se multiplica por su peso y la suma se divide por la suma de los pesos de las zonas consideradas.

La cobertura de un tipo de ayuda es el total recibido de ese tipo dividido por su demanda total positiva. Cuando el escenario carece de demandas positivas, la cobertura se reportará como **No aplica**.

**Pendiente — integrante 2.** Formular los objetivos y acordar la tolerancia con la que se conservará el óptimo de la primera etapa.

## 7. Restricciones

La reserva mínima preserva parte del inventario de un centro para cada ayuda. Una incompatibilidad impide enviar un tipo de ayuda por la ruta indicada. En esta etapa, la aplicación comprueba que la reserva sea válida respecto del inventario y que las incompatibilidades referencien ayudas existentes sin duplicados.

**Pendiente — integrante 2.** Escribir el sistema de restricciones del modelo y justificar sus límites. La validación de entrada ya implementada corresponde a una etapa previa al cálculo de envíos.

## 8. Explicación del modelo

El modelo se construirá desde las entidades y relaciones del JSON validado. Las cantidades conservarán la unidad de cada ayuda y se convertirán a carga común para calcular el uso de capacidad y el costo de transporte. La estrategia de cobertura opera sobre proporciones comparables entre tipos de ayuda.

**Pendiente — integrante 2.** Explicar la formulación definitiva, cómo se construye desde el escenario y cómo se obtienen los envíos y la demanda no atendida.

## 9. Justificación de las decisiones de modelamiento

El factor de carga permite aplicar límites comunes de capacidad sin perder el significado de cada unidad original. La cobertura usa proporciones porque sumar cantidades de ayudas de distintas unidades produciría un total sin una unidad interpretable. El promedio dentro de cada zona otorga igual importancia a sus tipos demandados. Los pesos de prioridad introducen la importancia relativa entre zonas en el objetivo ponderado.

La reserva protege existencias para usos posteriores y las incompatibilidades representan limitaciones de transporte de tipos específicos. La optimización lexicográfica permite reducir costos una vez determinada la mejor cobertura ponderada. Estas decisiones guían la formulación pendiente del integrante 2.

## 10. Arquitectura del software

`main.py` crea la ventana principal e inicia el ciclo de eventos. En `interfaz/`, la ventana coordina la navegación y mantiene un diccionario compartido del escenario. Inicio muestra su nombre, estado, conteos y validación. Los siete paneles de administración reutilizan tablas, diálogos y selectores. Los selectores consultan los registros del escenario abierto y conservan los IDs que enlazan las entidades.

`logica/` separa las operaciones de centros, ayudas, inventarios, prioridades, zonas, demandas y rutas en módulos independientes. Cada operación valida los datos antes de modificar el diccionario. Las bajas comprueban las referencias antes de eliminar un registro. Por ejemplo, una prioridad asignada a una zona debe reasignarse primero y una zona con demandas o rutas conserva sus dependencias hasta que se retiren.

```mermaid
flowchart TD
    A["Inicio de la aplicación"] --> B["Ventana y formularios"]
    B --> C["Reglas de cada entidad"]
    C --> D["Escenario en memoria"]
    D <--> E["Validación completa y archivos JSON"]
    D -.-> F["Optimización pendiente"]
    F -.-> G["Presentación de resultados pendiente"]
    classDef existente fill:#E4ECE1,stroke:#38654D,color:#20352F
    classDef pendiente fill:#FBF1DF,stroke:#A47B36,color:#513C19,stroke-dasharray:5 3
    class A,B,C,D,E existente
    class F,G pendiente
```

1. Al crear un escenario, la aplicación abre un borrador en memoria. Los formularios registran primero las entidades y luego sus relaciones, como demandas, inventarios y rutas.
2. Al guardar, `escenario.py` coordina la validación de tipos, cantidades, divisibilidad, identificadores y referencias. `archivos_json.py` escribe en un archivo temporal y solo reemplaza el destino tras completar la escritura.
3. Al cargar, el módulo de archivos analiza el JSON, detecta claves duplicadas y valida el diccionario antes de reemplazar el escenario abierto. La ventana compara el contenido actual con una copia de lo último guardado o cargado para detectar cambios. Antes de salir o reemplazar un escenario modificado, ofrece guardar, descartar o cancelar.

El paquete `optimizacion/` contiene los puntos de entrada para el integrante 2. `resolver_escenario()` ya valida el diccionario y pasa una copia al constructor pendiente. Cuando se implemente el motor, devolverá los datos del plan o el estado de resolución conforme al [contrato propuesto en el README](../README.md#contrato-de-integración-previsto). El integrante 3 usará esa salida para interpretar y presentar resultados. El equipo debe ratificar los campos y los estados antes de conectar la interfaz.

## 11. Tecnologías utilizadas

Python ejecuta la aplicación y sus validaciones. Tkinter aporta la base de la interfaz de escritorio y los diálogos de archivos. CustomTkinter proporciona los controles y el estilo visual. `ttk.Treeview` presenta las tablas seleccionables de administración. Pillow permite cargar y adaptar los iconos. JSON es el formato de persistencia y `unittest` ejecuta las pruebas de lógica.

Git se utiliza para el control de versiones y GitHub aloja el repositorio del equipo. Visual Studio Code se usa para editar, ejecutar y depurar el proyecto.

Python permite separar la validación y la lógica de negocio de la interfaz. CustomTkinter mantiene una presentación coherente entre formularios de escritorio. JSON facilita inspeccionar e intercambiar escenarios con los integrantes 2 y 3. La separación modular permite probar operaciones sobre el diccionario sin abrir la aplicación.

## 12. Solver seleccionado

La propuesta para ratificación del equipo es formular un MILP con PuLP y resolverlo con CBC. El dominio de las variables dependerá de la divisibilidad de la ayuda.

**Pendiente — integrante 2.** Integrar el solver, registrar sus versiones y configuración y confirmar el tratamiento de los estados y las tolerancias numéricas.

## 13. Descripción de las instancias de prueba

Se prepararon tres escenarios ficticios con datos fijos para que las pruebas del modelo sean reproducibles. `datos/escenario_ejemplo.json` se conserva como ejemplo de desarrollo.

| Archivo | Emergencia ficticia | Centros activos | Centros inactivos | Zonas | Tipos de ayuda | Rutas | Bloqueadas | Rutas con incompatibilidades | Zonas con oportunidad individual |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `instancia_pequena.json` | Inundaciones en Ribera Azul | 3 | 0 | 5 | 3 | 11 | 2 | 2 | 5 |
| `instancia_mediana.json` | Sismo en Valle de Piedra | 4 | 1 | 10 | 5 | 26 | 4 | 5 | 10 |
| `instancia_grande.json` | Incendios forestales en Sierra del Mirlo | 6 | 2 | 20 | 6 | 65 | 9 | 12 | 18 |

- **Pequeña.** Cinco zonas con prioridades distintas demandan agua, kits de alimentos y kits de higiene. Se combinan litros divisibles con kits indivisibles. El inventario tras las reservas es insuficiente y cada zona tiene al menos una oportunidad de envío individual. La escala permite explicar a mano cómo afectan los bloqueos y las incompatibilidades.
- **Mediana.** El sismo añade necesidades de mantas y material para cubierta. Las demandas, los inventarios, las capacidades y los costos varían entre zonas, centros y trayectos. Por ejemplo, algunas rutas tienen costos de 2.550, 2.975 y 3.825 COP por unidad común de carga. Un centro inactivo conserva sus existencias, que quedarán excluidas de los envíos en el modelo. Las reservas positivas y las incompatibilidades permiten distinguir límites de inventario de límites de transporte.
- **Grande.** La red parcial añade mascarillas a los otros cinco tipos. Las rutas y las demandas son heterogéneas. Colina del Mirlo tiene una conexión bloqueada desde un centro activo y conexiones desde centros inactivos. Portillo Sur solo está conectada a un centro inactivo. Estas dos zonas conservan demanda positiva y sirven para analizar casos sin conexión utilizable.

Según el apartado 13 del enunciado del proyecto final, la instancia pequeña requiere de 2 a 3 centros, de 3 a 5 zonas y de 2 a 3 tipos. Los tamaños de la mediana deben estar entre 4 y 6 centros, 8 y 15 zonas y 4 y 6 tipos. La grande exige al menos 8 centros, 20 zonas y 6 tipos. Las dimensiones elegidas, 3/5/3, 5/10/5 y 8/20/6, cumplen esos criterios.

Las tres instancias pasaron la validación del esquema y la comparación tras guardar y recargar una copia. La comprobación de oportunidades individuales considera centros activos, inventario tras la reserva, demanda positiva, capacidad de despacho, capacidad de ruta y compatibilidad. Se evalúa un posible envío a la vez. Estos conteos describen los datos de entrada. La distribución simultánea y las métricas experimentales quedan pendientes de la ejecución del modelo.

## 14. Resultados experimentales

**Pendiente — integrante 3.** Registrar los resultados obtenidos al ejecutar el modelo sobre las instancias definitivas, de acuerdo con las métricas solicitadas en el PDF.

## 15. Análisis del comportamiento computacional

**Pendiente — integrante 3.** Comparar el comportamiento observado al cambiar el tamaño y las características de las instancias. Sustentar el análisis con mediciones reproducibles.

## 16. Análisis de la instancia reducida mediante Branch and Bound

**Pendiente — integrantes 2 y 3.** El integrante 2 formulará la instancia reducida. El integrante 3 analizará la relajación lineal, la ramificación, las cotas y las podas, y comparará el resultado con el obtenido por el solver.

## 17. Conclusiones

**Pendiente — equipo.** Redactar las conclusiones con base en la implementación integrada, las pruebas definitivas y el análisis de resultados.
