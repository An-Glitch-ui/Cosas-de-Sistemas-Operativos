# Grupo 26 - Sistemas Operativos


## Integrantes:

|       Nombre y Apellido       |         GitLab      |    Discord       |
|-------------------------------|---------------------|------------------|
|      Andrea G. Frank          |    An-Glitch-ui     |  justAn (an.cwn) |
|                               |                     |                  |
|                               |                     |                  |


----------------------------------------------------------------

## Entregas:

### Historia: 
### Práctica 1:
#### Parte 1: subido
#### Parte 2: subido

### Práctica 2:
#### subido

### Práctica 3:
#### subido

### Práctica 4:
#### subido

----------------------------------------------------------------

## Devoluciones

<!-- devoluciones:inicio -->

----------------------------------------------------------------

### Práctica 1 - A corregir

Faltan corregir algunas cosas para dar por aprobada la práctica. Si no entienden las correcciones, consulten en clase. El batch se ejecuta y la máquina se apaga una sola vez, al final, pero el primer programa corre dos veces. Me gusta que la decisión de seguir con otro programa quede en el Kernel (`hayProgramasEnBatch` / `siguienteProgramaDelBatch`).

#### Detalles:
- En la versión con interrupciones el primer programa se ejecuta **dos veces**. `executeBatch` corre `self._batch[0]` pero no avanza `_indiceActual` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%201/con-interrupciones/so.py#L109-116)), así que en el primer `#KILL` `siguienteProgramaDelBatch` vuelve a devolver el programa 0 ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%201/con-interrupciones/so.py#L121-126)). En la salida se ve `Executing program: prg1.exe` en el tick 0 y otra vez en el tick 7, antes de prg2. Se arregla usando el mismo método para el primero:
  ```python
      def executeBatch(self, batch):
          self._batch = batch
          self._indiceActual = 0
          self.run(self.siguienteProgramaDelBatch())
  ```
- En el `main.py` de `sin-interrupciones` el batch quedó afuera del `if __name__ == '__main__':` ([líneas 31-37](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%201/sin-interrupciones/main.py#L31-37)). Funciona igual, pero conviene indentarlo dentro del bloque.
- Subieron la carpeta `__pycache__` de `sin-interrupciones`. El archivo `gitignore` que tienen en las otras prácticas no tiene efecto: se tiene que llamar `.gitignore` (con punto) y estar en la raíz del repo.

----------------------------------------------------------------

### Práctica 2 - Aprobada con comentario

La práctica está bien: los 3 procesos están en memoria a la vez, se intercalan con la E/S y terminan todos.

- Me gusta que hayan factorizado la lógica común de los `InterruptionHandlers` en el Kernel (`ejecutarSiCPUEstaIDLE` para #NEW e #IO_OUT y `ejecutarSiRQNoEstaVacia` para #KILL e #IO_IN).

#### Detalles:
- Al `PCB` le falta el `path` del programa (quedó comentado [acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/so.py#L345)). Lo agregaron en la Práctica 4, así que lo damos por corregido.
- El PID se genera adentro de `PCBTable.agregar` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/so.py#L324-328)), como efecto de agregar el PCB. Conviene que la tabla tenga un `getNewPID()` y que el PCB se cree afuera con ese PID.
- Quedó código que no se usa: `Dispatcher.execute` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/so.py#L312-317)), que además fallaría porque llama a `ejecutarSiRQNoEstaVacia(None)` con un argumento de menos, `Dispatcher.mandarAEjecutar` y el archivo `so2.py`. Los pueden borrar.
- Variables privadas: los handlers usan `self.kernel._running`, `self.kernel._dispatcher` o `self.kernel._pcbTable._list`, y el Dispatcher `pcb._pc` y `pcb._baseDir`. Si las definen como privadas (con `_`) no deberían usarse desde afuera de la clase: o no las definan como privadas, o agreguen getters/setters (o `@property`).
- En el `main.py` llaman dos veces a `HARDWARE.switchOn()` ([línea 17](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/main.py#L17) y [línea 41](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/main.py#L41)); alcanza con una.
- No es necesario apagar la máquina desde esta práctica, pero la condición que usan ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%202/so.py#L116-120), todos los PCB en TERMINATED) es correcta: no se apaga con procesos esperando E/S.

----------------------------------------------------------------

### Práctica 3 - Aprobada

La práctica está muy bien. Probamos los 4 schedulers por separado y todos se comportan como corresponde.

- Me gusta que la expropiación la decida el Scheduler (`hayQueExpropiar`) en un único lugar que comparten #NEW e #IO_OUT ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%203/so.py#L273-287)), y que el expropiativo solo redefina ese método.
- El quantum se setea solo en el `RoundRobin` y el timer se resetea en cada cambio de contexto.
- Implementaron correctamente aging (por proceso, según los ticks que lleva en READY, y se restablece la prioridad al despacharlo).
- Implementaron el Gantt.

Dejo algunos detalles de diseño y de estilo. No es necesario que los corrijan.

#### Detalles:
- El `NewInterruptionHandler` crea el PCB directamente en estado READY ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%203/so.py#L138)). El PCB debería nacer en NEW; después `ejecutarSiCPUEstaIDLE` ya lo pasa a RUNNING o READY según corresponda.
- El reset del timer lo hacen en `Kernel.ponerAEjecutar` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%203/so.py#L265-269)). Funciona, pero sería más natural que lo haga el `Dispatcher.load()`, que es el responsable del cambio de contexto.
- El bloque "sacar al proceso de la CPU" (`save`, cambio de estado y `_running = None`) sigue repetido en #KILL, #IO_IN, #TIMEOUT y en la expropiación. Lo podrían factorizar también en el Kernel, como hicieron con la otra parte.
- Con `TICKS_PARA_ENVEJECER = 3` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%203/so.py#L20)) el aging es tan rápido que, con los programas del `main.py`, Prioridad no expropiativo da exactamente el mismo orden que FCFS. Para mostrar la diferencia entre los schedulers conviene un valor más grande o prioridades más separadas.
- La clase base de los schedulers se llama `ReadyQueue` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%203/so.py#L388)); como también decide expropiación y quantum, `Scheduler` sería un nombre más representativo.
- A partir de Python 3.6 existen los [f-strings](https://docs.python.org/3/tutorial/inputoutput.html#tut-f-strings), que son más cómodos para formatear texto. Así
  ```python
  log.logger.info(txt + " (expropió al pcb {0})".format(viejo.pid))
  ```
  queda más claro como
  ```python
  log.logger.info(f"{txt} (expropió al pcb {viejo.pid})")
  ```
- Siguen pendientes los detalles de la Práctica 2 (path en el PCB, variables privadas usadas desde afuera).

----------------------------------------------------------------

### Práctica 4 - Aprobada

La práctica está muy bien. Los programas se cargan desde el FileSystem, paginados, y al terminar se liberan sus frames. Funciona con los 4 schedulers.

- Me gusta que, cuando no hay frames libres, el programa no se pierda: queda en una cola de espera y se vuelve a intentar cargar en cada #KILL ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%204/so.py#L330-335)). Con su `main.py` se ve cómo `prg3` espera a que termine `prg2`.

#### Detalles:
- El `Loader` solo escribe las instrucciones en memoria ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%204/so.py#L340-350)); leer el programa del FileSystem, calcular la cantidad de páginas, pedir los frames y armar la page table lo hace `Kernel.intentarCargar` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%204/so.py#L309-328)). Conviene que todo eso sea responsabilidad del `Loader`: que reciba el path y devuelva la page table.
- Si un programa es más grande que toda la memoria queda para siempre en la cola de espera y, cuando terminan los demás, la máquina se apaga sin avisar (lo probamos con un programa de 30 instrucciones). Estaría bueno detectarlo en el #NEW y loguear un error.
- `MemoryManager.freeFrames()` devuelve la lista de frames libres, pero el comentario dice otra cosa, y lo mismo pasa con el de `allocFrames` ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%204/so.py#L556-564)). Y `FileSystem.write` ignora en silencio si el path ya existe ([acá](https://gitlab.com/26-s2-26/grupo-26/-/blob/cfa6eec86ba0d1e2f616edfe409b5e1462affc57/TP%204/so.py#L574-576)).
- Siguen los detalles de diseño de las prácticas anteriores (variables privadas usadas desde afuera, PCB creado en READY).

----------------------------------------------------------------

<!-- devoluciones:fin -->
