# Informe técnico | Red de Ayuda

**Sistema de Optimización para la Distribución de Ayudas Humanitarias**  
Proyecto final de Análisis y Diseño de Algoritmos II

Informe técnico del sistema implementado para el proyecto final.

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

En el modelo implementado, los centros inactivos no pueden enviar ayudas y se excluyen las rutas bloqueadas o inexistentes. Las cantidades recibidas no superan las demandas y las reservas mínimas se mantienen en los centros.

Cuando no existan demandas positivas, la solución prevista conservará los inventarios, tendrá costo de transporte cero y registrará todas las coberturas como **No aplica**.

## 3. Definición de conjuntos e índices

El JSON identifica centros, zonas, tipos de ayuda, prioridades y rutas mediante ID. Cada ruta referencia su centro de origen y zona de destino. Cada zona referencia una prioridad. Inventarios, reservas y demandas se indexan por ID del tipo de ayuda dentro de su centro o zona.

Se definen los siguientes conjuntos e índices:

- \(C\): conjunto de centros de almacenamiento, con índice \(c\).
- \(Z\): conjunto de zonas afectadas, con índice \(z\).
- \(A\): conjunto de tipos de ayuda, con índice \(a\).
- \(R\): conjunto de rutas registradas, con índice \(r\). Cada ruta conecta un centro \(o(r)\) con una zona \(d(r)\).
- \(A_z\): tipos de ayuda con demanda positiva en la zona \(z\).
- \(R_{za}\): rutas disponibles que llegan a la zona \(z\) y permiten transportar la ayuda \(a\).

Las combinaciones no disponibles (rutas bloqueadas, centros inactivos o incompatibilidades) se excluyen al generar las variables. Esto equivale a fijar sus cantidades de envío en cero.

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

Se utilizan los siguientes parámetros:

- \(I_{ca}\): inventario de la ayuda \(a\) en el centro \(c\).
- \(S_{ca}\): reserva mínima de la ayuda \(a\) en el centro \(c\).
- \(Q_{za}\): demanda de la ayuda \(a\) en la zona \(z\).
- \(D_c\): capacidad de despacho del centro \(c\), en unidades comunes de carga (UC).
- \(K_r\): capacidad de transporte de la ruta \(r\), en UC.
- \(P_r\): costo por UC transportada en la ruta \(r\), en COP.
- \(F_a\): factor de carga de una unidad de la ayuda \(a\).
- \(W_z\): peso de prioridad de la zona \(z\).
- \(n_z=|A_z|\): cantidad de tipos de ayuda con demanda positiva en la zona \(z\).
- \(T_z=\sum_{a\in A_z}Q_{za}\): se usa únicamente como referencia de demanda; no se suman cantidades de unidades distintas en la función objetivo.

## 5. Variables de decisión

Se define una variable de cantidad enviada por ruta y tipo de ayuda. Serán continuas para ayudas divisibles y enteras para ayudas indivisibles.

La variable de decisión es:

\[
x_{ra} = \text{cantidad de ayuda }a\text{ enviada por la ruta }r.
\]

Su dominio depende de la configuración del tipo de ayuda:

\[
x_{ra}\geq 0, \qquad
x_{ra}\in\mathbb{Z}\text{ si la ayuda }a\text{ es indivisible}.
\]

Para ayudas divisibles, \(x_{ra}\) es continua. Solo se crea una variable si la ruta está habilitada, el centro está activo, la ayuda no es incompatible y la zona tiene demanda positiva de esa ayuda.

## 6. Función objetivo

La estrategia implementada es lexicográfica. Primero se maximiza la cobertura ponderada por prioridades. Después se minimiza el costo de transporte manteniendo la cobertura óptima dentro de las tolerancias numéricas del solver.

La cobertura de una necesidad es la razón entre la cantidad recibida y su demanda positiva. La cobertura de una zona promedia dichas razones entre sus tipos con demanda positiva. La cobertura global promedia los valores de las zonas que tienen al menos una demanda positiva. Para la cobertura ponderada, cada cobertura de zona se multiplica por su peso y la suma se divide por la suma de los pesos de las zonas consideradas.

La cobertura de un tipo de ayuda es el total recibido de ese tipo dividido por su demanda total positiva. Cuando el escenario carece de demandas positivas, la cobertura se reportará como **No aplica**.

Se maximiza la cobertura ponderada de las zonas. La cobertura de una zona es el promedio de las proporciones atendidas de sus tipos de ayuda:

\[
C_z=\frac{1}{n_z}\sum_{a\in A_z}
\frac{\sum_{r\in R_{za}}x_{ra}}{Q_{za}}.
\]

La función objetivo de la primera etapa es:

\[
\max\quad
\frac{\sum_{z\in Z^+}W_z C_z}
{\sum_{z\in Z^+}W_z},
\]

donde \(Z^+\) contiene las zonas con al menos una demanda positiva. El denominador es constante, por lo que el solver maximiza el numerador normalizado por la suma de pesos.

En la segunda etapa se minimiza el costo de transporte:

\[
\min\quad
\sum_{r\in R}\sum_{a\in A}
P_r F_a x_{ra}.
\]

La segunda etapa agrega una restricción que exige conservar la cobertura óptima de la primera etapa con una tolerancia numérica de \(10^{-9}\). Así, el costo no puede mejorar a costa de reducir de forma relevante la cobertura ponderada.

## 7. Restricciones

La reserva mínima preserva parte del inventario de un centro para cada ayuda. Una incompatibilidad impide enviar un tipo de ayuda por la ruta indicada. Antes de resolver, la aplicación valida que la reserva sea válida respecto del inventario y que las incompatibilidades referencien ayudas existentes sin duplicados.

El modelo incluye las siguientes restricciones:

**1. Inventario disponible después de la reserva**

\[
\sum_{r:o(r)=c}x_{ra}\leq I_{ca}-S_{ca}
\qquad \forall c\in C, a\in A.
\]

**2. Capacidad de despacho del centro**

\[
\sum_{r:o(r)=c}\sum_{a\in A}F_a x_{ra}
\leq D_c
\qquad \forall c\in C.
\]

**3. Capacidad de cada ruta**

\[
\sum_{a\in A}F_a x_{ra}\leq K_r
\qquad \forall r\in R.
\]

**4. Demanda máxima por zona y tipo de ayuda**

\[
\sum_{r:d(r)=z}x_{ra}\leq Q_{za}
\qquad \forall z\in Z,a\in A.
\]

**5. No negatividad e indivisibilidad**

\[
x_{ra}\geq 0,
\]

y \(x_{ra}\) es entero cuando la ayuda es indivisible.

**6. Rutas bloqueadas, centros inactivos e incompatibilidades**

No se crean variables para estas combinaciones. Por tanto, no pueden generar envíos.

La demanda no atendida se calcula después de resolver:

\[
N_{za}=Q_{za}-\sum_{r:d(r)=z}x_{ra}.
\]

Esta cantidad no necesita una variable adicional porque queda determinada por las decisiones de envío. Las reservas mínimas y las incompatibilidades son las dos restricciones adicionales elegidas por el equipo.

## 8. Explicación del modelo

El modelo se construye desde las entidades y relaciones del JSON validado. Las cantidades conservarán la unidad de cada ayuda y se convertirán a carga común para calcular el uso de capacidad y el costo de transporte. La estrategia de cobertura opera sobre proporciones comparables entre tipos de ayuda.

El constructor recorre las listas de centros, zonas, ayudas y rutas del JSON. Para cada ruta disponible revisa el estado del centro, el bloqueo y las incompatibilidades. Después crea una variable por cada combinación válida de ruta y ayuda que tenga demanda positiva y disponibilidad de inventario.

Los límites de inventario, despacho, ruta y demanda se construyen agrupando las variables que comparten el centro, la ruta o el destino. Las capacidades se expresan en UC multiplicando cada envío por el factor de carga de su ayuda. El costo también se calcula en UC, multiplicando la cantidad por el factor y por el costo unitario de la ruta.

El modelo se resuelve en dos etapas con `scipy.optimize.milp` y el solver HiGHS. La salida se transforma en listas de envíos, recepciones, cantidades atendidas y no atendidas, inventarios restantes, rutas utilizadas y porcentajes de cobertura. El escenario original no se modifica.

## 9. Justificación de las decisiones de modelamiento

El factor de carga permite aplicar límites comunes de capacidad sin perder el significado de cada unidad original. La cobertura usa proporciones porque sumar cantidades de ayudas de distintas unidades produciría un total sin una unidad interpretable. El promedio dentro de cada zona otorga igual importancia a sus tipos demandados. Los pesos de prioridad introducen la importancia relativa entre zonas en el objetivo ponderado.

La reserva protege existencias para usos posteriores y las incompatibilidades representan limitaciones de transporte de tipos específicos. La optimización lexicográfica permite reducir costos una vez determinada la mejor cobertura ponderada. Estas decisiones se aplican en el modelo MILP implementado.

## 10. Arquitectura del software

`main.py` crea la ventana principal e inicia el ciclo de eventos. En `interfaz/`, la ventana coordina la navegación y mantiene un diccionario compartido del escenario. Inicio muestra su nombre, estado, conteos y validación. Los siete paneles de administración reutilizan tablas, diálogos y selectores. Los selectores consultan los registros del escenario abierto y conservan los IDs que enlazan las entidades.

`logica/` separa las operaciones de centros, ayudas, inventarios, prioridades, zonas, demandas y rutas en módulos independientes. Cada operación valida los datos antes de modificar el diccionario. Las bajas comprueban las referencias antes de eliminar un registro. Por ejemplo, una prioridad asignada a una zona debe reasignarse primero y una zona con demandas o rutas conserva sus dependencias hasta que se retiren.

```mermaid
flowchart TD
    A["Inicio de la aplicación"] --> B["Ventana y formularios"]
    B --> C["Reglas de cada entidad"]
    C --> D["Escenario en memoria"]
    D <--> E["Validación completa y archivos JSON"]
    D --> F["Modelo MILP y solver"]
    F --> G["Resultados e interpretación"]
    classDef existente fill:#E4ECE1,stroke:#38654D,color:#20352F
    class A,B,C,D,E,F,G existente
```

1. Al crear un escenario, la aplicación abre un borrador en memoria. Los formularios registran primero las entidades y luego sus relaciones, como demandas, inventarios y rutas.
2. Al guardar, `escenario.py` coordina la validación de tipos, cantidades, divisibilidad, identificadores y referencias. `archivos_json.py` escribe en un archivo temporal y solo reemplaza el destino tras completar la escritura.
3. Al cargar, el módulo de archivos analiza el JSON, detecta claves duplicadas y valida el diccionario antes de reemplazar el escenario abierto. La ventana compara el contenido actual con una copia de lo último guardado o cargado para detectar cambios. Antes de salir o reemplazar un escenario modificado, ofrece guardar, descartar o cancelar.

El paquete `optimizacion/` construye y ejecuta el modelo MILP. `resolver_escenario()` valida el diccionario, construye las variables y restricciones, ejecuta las dos etapas del solver y devuelve los resultados para que la interfaz los presente. La interfaz no participa en los cálculos matemáticos.

## 11. Tecnologías utilizadas

Python ejecuta la aplicación y sus validaciones. Tkinter aporta la base de la interfaz de escritorio y los diálogos de archivos. CustomTkinter proporciona los controles y el estilo visual. `ttk.Treeview` presenta las tablas seleccionables de administración. Pillow permite cargar y adaptar los iconos. JSON es el formato de persistencia, NumPy representa los vectores del modelo, SciPy/HiGHS resuelve el MILP y `unittest` ejecuta las pruebas de lógica.

Git se utiliza para el control de versiones y GitHub aloja el repositorio del equipo. Visual Studio Code se usa para editar, ejecutar y depurar el proyecto.

Python permite separar la validación y la lógica de negocio de la interfaz. CustomTkinter mantiene una presentación coherente entre formularios de escritorio. JSON facilita inspeccionar e intercambiar escenarios con los integrantes 2 y 3. La separación modular permite probar operaciones sobre el diccionario sin abrir la aplicación.

## 12. Solver seleccionado

Se utiliza `scipy.optimize.milp`, que resuelve modelos lineales enteros mixtos mediante HiGHS. Esta herramienta permite combinar variables continuas e enteras en un mismo modelo. Se eligió porque el proyecto necesita representar ayudas divisibles e indivisibles y porque permite construir las restricciones de forma dinámica desde los datos del escenario.

La optimización se ejecuta en dos etapas:

1. Maximizar la cobertura ponderada por prioridades.
2. Minimizar el costo de transporte sin reducir la cobertura óptima más allá de una tolerancia de \(10^{-9}\).

El estado `optima` se presenta cuando las dos etapas terminan con optimalidad demostrada. Si se encuentra un plan válido pero no se demuestra la optimalidad completa, se informa `factible`. Los demás estados permiten identificar ausencia de solución, infactibilidad, falta de acotación o error.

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

Las tres instancias pasaron la validación del esquema y la comparación tras guardar y recargar una copia. La comprobación de oportunidades individuales considera centros activos, inventario tras la reserva, demanda positiva, capacidad de despacho, capacidad de ruta y compatibilidad. Se evalúa un posible envío a la vez. Estos conteos describen los datos de entrada. El modelo se ejecutó sobre las tres instancias y sus resultados experimentales se presentan en el apartado 14.

## 14. Resultados experimentales

Las tres instancias definitivas se resolvieron con el mismo modelo y la misma configuración. Los tiempos son mediciones de una ejecución de referencia; pueden cambiar según el computador, la versión de Python y la carga del sistema.

| Instancia | Variables | Restricciones | Tiempo (s) | Cobertura global | Cobertura ponderada | Costo estimado (COP) | Envíos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pequeña | 23 | 34 | 0,019 | 67,45 % | 76,97 % | 4.170.524,98 | 19 |
| Mediana | 80 | 88 | 0,815 | 61,33 % | 60,53 % | 20.182.831,62 | 59 |
| Grande | 231 | 185 | 18,847 | 62,13 % | 67,66 % | 57.413.561,97 | 140 |

En las tres instancias el solver reportó el estado `optima`. La cobertura global es el promedio simple de las zonas con demanda positiva. La cobertura ponderada incorpora el peso de prioridad de cada zona. El costo se calcula en COP por unidad común de carga transportada.

La demanda no atendida se presenta por zona y tipo de ayuda en el panel de resultados de Inicio. No se suman las cantidades pendientes de tipos distintos en un único total, porque pueden tener unidades diferentes (litros, kits, unidades, etc.). La aplicación también muestra el inventario restante por centro y los porcentajes de cobertura por tipo de ayuda.

Las pruebas automáticas verifican, además, que no se utilicen rutas bloqueadas ni centros inactivos, que se respeten las reservas y demandas, que las ayudas indivisibles se envíen en cantidades enteras y que el escenario original no sea modificado.

## 15. Análisis del comportamiento computacional

El número de variables crece con las combinaciones posibles de rutas y tipos de ayuda que cumplen las condiciones de disponibilidad. Por eso no depende solamente del número de centros, zonas y tipos, sino también de cuántas rutas estén habilitadas, de las incompatibilidades y de las demandas positivas.

En las instancias evaluadas, el tamaño pasó de 23 variables y 34 restricciones en la pequeña a 231 variables y 185 restricciones en la grande. El tiempo aumentó de 0,019 segundos a 18,847 segundos. El crecimiento del tiempo no es necesariamente lineal: el modelo contiene variables enteras y el solver debe explorar alternativas para demostrar optimalidad.

La instancia mediana necesitó 0,815 segundos, mientras que la grande necesitó aproximadamente 23 veces más tiempo. Esto muestra que la cantidad de variables por sí sola no determina el tiempo; también influyen la estructura de las restricciones, la cantidad de variables enteras y la dificultad de las decisiones de asignación.

Los resultados son una medición de referencia, no una garantía de tiempo para cualquier equipo. Para comparar computadores de manera justa deben mantenerse las mismas instancias, versiones de dependencias y condiciones de ejecución.

## 16. Análisis de la instancia reducida mediante Branch and Bound

Para explicar el procedimiento manualmente se utiliza una instancia reducida con un centro, una zona, una ruta y dos tipos de ayuda indivisibles:

- Ayuda 1: demanda de 1 kit, factor de carga 4 UC.
- Ayuda 2: demanda de 1 kit, factor de carga 3 UC.
- Capacidad de la ruta: 5 UC.
- Inventario disponible: al menos 1 unidad de cada ayuda.
- Capacidad de despacho del centro: al menos 5 UC.
- Ambas ayudas tienen la misma prioridad y la zona tiene demanda positiva de los dos tipos.
- El costo por UC es igual para ambas ayudas.

**Variables de decisión**

- \(x_1\): cantidad de kits de la ayuda 1 enviados.
- \(x_2\): cantidad de kits de la ayuda 2 enviados.

Como las ayudas son indivisibles, \(x_1,x_2\in\{0,1\}\).

**Modelo entero**

\[
\max\quad \frac{x_1+x_2}{2}
\]

Sujeto a la capacidad de la ruta:

\[
4x_1+3x_2\leq 5
\]

Y a los dominios:

\[
x_1,x_2\in\{0,1\}.
\]

**Relajación lineal**

Se reemplazan las condiciones enteras por:

\[
0\leq x_1\leq 1,\qquad 0\leq x_2\leq 1.
\]

La solución de la relajación es:

\[
x_1=0,5,\qquad x_2=1.
\]

Su valor de cobertura es:

\[
Z_{LP}=\frac{0,5+1}{2}=0,75.
\]

Como \(x_1=0,5\) es fraccionaria, todavía no es una solución válida para el problema entero.

**Ramificación**

Se selecciona \(x_1\) para ramificar, porque su valor en la relajación es fraccionario. Se crean dos ramas:

- Rama izquierda: \(x_1=0\). La mejor solución es \(x_2=1\), con cobertura \(0,5\). Es entera y se convierte en la primera solución incumbente.
- Rama derecha: \(x_1=1\). La capacidad deja \(3x_2\leq 1\), por lo que la relajación entrega \(x_2=1/3\), con cota superior \(2/3\). Como \(x_2\) sigue siendo fraccionaria, se ramifica nuevamente.

En la rama derecha se crean dos subramas:

- \(x_2=0\): queda \(x_1=1\), solución entera con cobertura \(0,5\).
- \(x_2=1\): se requerirían \(4+3=7\) UC, pero la capacidad es 5 UC. Esta rama es infactible y se poda.

**Árbol resumido**

```text
                 Raíz: LP (0,5 ; 1)
                    Cota = 0,75
                    ramificar x1
                   /             \\
              x1 = 0             x1 = 1
           (0 ; 1)               LP (1 ; 1/3)
           Z = 0,50              Cota = 0,6667
           entera                ramificar x2
                                  /          \\
                              x2 = 0        x2 = 1
                           (1 ; 0)         infactible
                           Z = 0,50        4 + 3 > 5
                           entera          PODA
```

**Cotas y decisión**

Para un problema de maximización, la relajación lineal proporciona una cota superior. La mejor solución entera encontrada tiene valor \(0,5\). Las dos soluciones enteras posibles alcanzan ese mismo valor: enviar solamente la ayuda 1 o enviar solamente la ayuda 2. Por tanto, la cobertura óptima entera es \(0,5\).

Como ambas alternativas cubren la misma proporción, la segunda etapa de minimización del costo selecciona la ayuda 2: consume 3 UC en lugar de 4 UC y, con el mismo costo por UC, resulta más económica.

La rama \(x_2=1\) se poda por infactibilidad. Las ramas que producen soluciones enteras se cierran porque ya no requieren más ramificación. Este ejemplo muestra por qué la solución de la relajación lineal sirve como cota, pero no siempre puede utilizarse directamente como solución final del problema entero.

## 17. Conclusiones

El proyecto integra el registro y validación de escenarios con un modelo de optimización que se construye dinámicamente a partir de los datos. La aplicación admite cantidades parametrizables de centros, zonas, ayudas y rutas, sin fijar estos elementos en el código.

El modelo considera inventarios, reservas mínimas, capacidades de despacho y transporte, demandas máximas, rutas bloqueadas, centros inactivos e incompatibilidades. La función objetivo prioriza la cobertura de las zonas según su peso y luego reduce el costo de transporte sin sacrificar la cobertura alcanzada.

Las pruebas sobre las instancias pequeña, mediana y grande confirmaron que el solver obtiene soluciones óptimas para los escenarios definidos. También se verificó que la aplicación respeta las restricciones y conserva los datos originales durante la optimización.

Finalmente, el análisis reducido de Branch and Bound permite observar la diferencia entre la relajación lineal y la solución entera, el uso de cotas y la poda de ramas infactibles. Como trabajo de cierre del equipo, se recomienda repetir las mediciones en el computador de sustentación y comprobar el funcionamiento de la interfaz con las tres instancias.
