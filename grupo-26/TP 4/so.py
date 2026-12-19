#!/usr/bin/env python

from hardware import *
import log

## como en hardware.py, se dan a conocer los 5 estados que el kernel va a manejar
ESTADO_NEW = "#NEW"
ESTADO_READY = "#READY"
ESTADO_WAITING = "#WAITING"
ESTADO_RUNNING = "#RUNNING"
ESTADO_TERMINATED = "#TERMINATED"

## 4 schedulers
SCHEDULER_FCFS = "#FCFS"
SCHEDULER_PRIORITYP = "#PriorityPreemptive"
SCHEDULER_PRIORITYNP = "#PriorityNonPreemptive"
SCHEDULER_ROUND_ROBIN = "#Round-Robin"

## cuantos ticks tiene que esperar un pcb en la ready queue para mejorar su prioridad en 1 (aging)
TICKS_PARA_ENVEJECER = 3

## quantum del round robin
QUANTUM_ROUND_ROBIN = 4


## emulates a compiled program
class Program():

    def __init__(self, name, instructions):
        self._name = name
        self._instructions = self.expand(instructions)

    @property
    def name(self):
        return self._name

    @property
    def instructions(self):
        return self._instructions

    def addInstr(self, instruction):
        self._instructions.append(instruction)

    def expand(self, instructions):
        expanded = []
        for i in instructions:
            if isinstance(i, list):
                ## is a list of instructions
                expanded.extend(i)
            else:
                ## a single instr (a String)
                expanded.append(i)

        ## now test if last instruction is EXIT
        ## if not... add an EXIT as final instruction
        last = expanded[-1]
        if not ASM.isEXIT(last):
            expanded.append(INSTRUCTION_EXIT)

        return expanded

    def __repr__(self):
        return "Program({name}, {instructions})".format(name=self._name, instructions=self._instructions)


## emulates an Input/Output device controller (driver)
class IoDeviceController():

    def __init__(self, device):
        self._device = device
        self._waiting_queue = []      # <----------------------------------------------------- WQ
        self._currentPCB = None

    def runOperation(self, pcb, instruction):
        pair = {'pcb': pcb, 'instruction': instruction}
        # append: adds the element at the end of the queue
        self._waiting_queue.append(pair)
        # try to send the instruction to hardware's device (if is idle)
        self.__load_from_waiting_queue_if_apply()

    def getFinishedPCB(self):
        finishedPCB = self._currentPCB
        self._currentPCB = None
        self.__load_from_waiting_queue_if_apply()
        return finishedPCB

    def __load_from_waiting_queue_if_apply(self):
        if (len(self._waiting_queue) > 0) and self._device.is_idle:
            ## pop(): extracts (deletes and return) the getNext element in queue
            pair = self._waiting_queue.pop(0)
            pcb = pair['pcb']
            instruction = pair['instruction']
            self._currentPCB = pcb
            self._device.execute(instruction)

    def __repr__(self):
        return "IoDeviceController for {deviceID} running: {currentPCB} waiting: {waiting_queue}".format(deviceID=self._device.deviceId, currentPCB=self._currentPCB, waiting_queue=self._waiting_queue)


## emulates the  Interruptions Handlers
class AbstractInterruptionHandler():
    def __init__(self, kernel):
        self._kernel = kernel

    @property
    def kernel(self):
        return self._kernel

    def execute(self, irq):
        log.logger.error("-- EXECUTE MUST BE OVERRIDEN in class {classname}".format(classname=self.__class__.__name__))


class KillInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        pcb = self.kernel.running
        if pcb is None:
            return
        pcb.state = ESTADO_TERMINATED
        self.kernel.dispatcher.save(pcb)
        self.kernel.running = None
        texto = "KILL - =========Ejecutado========="
        self.kernel.ejecutarSiRQNoEstaVacia(texto)
        self.kernel.memoryManager.liberarFrames(pcb.pageTable.values())
        self.kernel.reintentarEspera()      # <-- antes del chequeo de apagado, se fija si hay programas que quedaron colados al no haber frames libres

        # si ya terminaron todos los procesos, imprimimos el gantt y apagamos
        ###if all(proceso.state == ESTADO_TERMINATED for proceso 
        ###        in self.kernel._pcbTable._list):
        ###            self.kernel._gantt.imprimir()
        ###            HARDWARE.switchOff()
        if self.kernel.pcbTable.todosTerminados():
            self.kernel.gantt.imprimir()
            HARDWARE.switchOff()


class NewInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        path = irq.parameters['path']
        priority = irq.parameters['priority']

        ###if self.kernel.fileSystem.obtenerPrgConPath(path) is None:
        program = self.kernel.fileSystem.obtenerPrgConPath(path)
        if program is None:
            log.logger.error("NEW - no existe el programa " + path)
            return None

        # rechaza programas que nunca entrarian en la memoria, en vez de dejarlos esperando indefinidamente
        frameSize = HARDWARE.mmu.frameSize
        paginasNecesarias = (len(program.instructions)+frameSize-1) // frameSize
        framesTotales = HARDWARE.memory.size // frameSize
        if paginasNecesarias > framesTotales:
            log.logger.error("El programa con el path "+path+" es demasiado grande para la memoria disponible...")
            return
        
        if not self.kernel.intentarCargar(path, priority):
            log.logger.info("NEW - sin frames libres, el programa con el path " + path + " queda en la cola de espera...")
            self.kernel.agregarAColaDeEspera(path, priority)


class IoInInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        pcb = self.kernel.running
        if pcb is None:
            return
        pcb.state = ESTADO_WAITING
        self.kernel.dispatcher.save(pcb)
        self.kernel.running = None
        self.kernel.ioDeviceController.runOperation(pcb, irq.parameters)
        texto = "IoIn - =========Ejecutado========="
        self.kernel.ejecutarSiRQNoEstaVacia(texto)


class IoOutInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        pcb = self.kernel.ioDeviceController.getFinishedPCB()
        log.logger.info(self.kernel.ioDeviceController)
        texto = "IO_OUT - =========Ejecutado========="
        self.kernel.ejecutarSiCPUEstaIDLE(pcb, texto)


class TimeoutInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        kernel = self.kernel
        pcb = kernel.running
        HARDWARE.timer.reset()

        # solo el round robin saca al proceso cuando se le acaba el quantum
        if not kernel.scheduler.usaQuantum:
            return

        if pcb is None or kernel.scheduler.isEmpty():
            return

        kernel.dispatcher.save(pcb)
        pcb.state = ESTADO_READY
        kernel.scheduler.add(pcb)
        kernel.running = None
        texto = "TIMEOUT - =========Ejecutado========="
        kernel.ejecutarSiRQNoEstaVacia(texto)


class StatInterruptionHandler(AbstractInterruptionHandler):
    # se ejecuta en cada tick y anota quien esta usando el CPU (para el gantt)
    def execute(self, irq):
        self.kernel.gantt.registrar(HARDWARE.clock.currentTick, self.kernel.running)


# emulates the core of an Operative System
class Kernel():
    def __init__(self, tipo_scheduler, frameSize=5):
        ## controls the Hardware's I/O Device
        self._frameSize = frameSize
        self._ioDeviceController = IoDeviceController(HARDWARE.ioDevice)
        self._dispatcher = Dispatcher(self)
        self._loader = Loader(self._frameSize)
        self._pcbTable = PCBTable()
        self._running = None
        self._gantt = Gantt()
        self._memoryManager = MemoryManager(HARDWARE.memory.size // self._frameSize)
        self._fileSystem = FileSystem()
        HARDWARE.mmu.frameSize = self._frameSize    #setear el tamaño del frame (25/5=5)
        self._colaDeEspera = []    # para los programas que se cuelguen en el NEW al momento de pedir frames libres y no hayan

        # el scheduler se elige al crear el kernel ("en frio")
        self._scheduler = self.sch(tipo_scheduler)

        ## setup interruption handlers
        killHandler = KillInterruptionHandler(self)
        HARDWARE.interruptVector.register(KILL_INTERRUPTION_TYPE, killHandler)

        ioInHandler = IoInInterruptionHandler(self)
        HARDWARE.interruptVector.register(IO_IN_INTERRUPTION_TYPE, ioInHandler)

        ioOutHandler = IoOutInterruptionHandler(self)
        HARDWARE.interruptVector.register(IO_OUT_INTERRUPTION_TYPE, ioOutHandler)

        newHandler = NewInterruptionHandler(self)
        HARDWARE.interruptVector.register(NEW_INTERRUPTION_TYPE, newHandler)

        timeoutHandler = TimeoutInterruptionHandler(self)
        HARDWARE.interruptVector.register(TIMEOUT_INTERRUPTION_TYPE, timeoutHandler)

        statHandler = StatInterruptionHandler(self)
        HARDWARE.interruptVector.register(STAT_INTERRUPTION_TYPE, statHandler)
        HARDWARE.cpu.enable_stats = True



    @property
    def fileSystem(self):
        return self._fileSystem

    @property
    def scheduler(self):
        return self._scheduler

    @property
    def dispatcher(self):
        return self._dispatcher

    @property
    def pcbTable(self):
        return self._pcbTable

    @property
    def running(self):
        return self._running

    @running.setter
    def running(self, pcb):
        self._running = pcb

    @property
    def gantt(self):
        return self._gantt

    @property
    def memoryManager(self):
        return self._memoryManager

    def sch(self, scheduler_type):
        if self._running is not None or not self._pcbTable.isEmpty():    # por si se cambia el sch cuando ya hay programas ejecutandose
            raise RuntimeError("El scheduler solo se puede cambiar antes de ejecutar procesos")

        if scheduler_type == SCHEDULER_FCFS:
            self._scheduler = FCFS()
        elif scheduler_type == SCHEDULER_PRIORITYP:
            self._scheduler = PriorityPreemptive()
        elif scheduler_type == SCHEDULER_PRIORITYNP:
            self._scheduler = PriorityNonPreemptive()
        elif scheduler_type == SCHEDULER_ROUND_ROBIN:
            self._scheduler = RoundRobin()
        else:
            raise ValueError("Ese tipo de scheduler no existe en este S.O., sólo puedes elegir entre los siguientes 4 tipos: "
                             "-First Come-First Served, "
                             "-Prioridad Expropiativo, "
                             "-prioridad NO Expropiativo y "
                             "-Round Robin con quantum 4.")
        return self._scheduler

    @property
    def ioDeviceController(self):
        return self._ioDeviceController

    ## emulates a "system call" for programs execution
    def run(self, path, prioridad):
        parameters = {'path': path, 'priority': prioridad}
        newIRQ = IRQ(NEW_INTERRUPTION_TYPE, parameters)
        HARDWARE.interruptVector.handle(newIRQ)
        log.logger.info("\n Executing program from: {path}".format(path=path))
        log.logger.info(HARDWARE)

    def __repr__(self):
        return "Kernel "

    def ponerAEjecutar(self, pcb):
        pcb.state = ESTADO_RUNNING
        self._dispatcher.load(pcb)
        HARDWARE.timer.reset()
        self._running = pcb



    def ejecutarSiCPUEstaIDLE(self, pcb, txt):     # para las interrupciones de NEW y IoOut
        if self._running is None:
            self.ponerAEjecutar(pcb)
            log.logger.info(txt)
        elif self._scheduler.hayQueExpropiar(pcb, self._running):
            # solo el priority expropiativo llega acá: el que corría vuelve a la RQ
            viejo = self._running
            self._dispatcher.save(viejo)
            viejo.state = ESTADO_READY
            self._scheduler.add(viejo)
            self.ponerAEjecutar(pcb)
            log.logger.info(txt + " (expropió al pcb {0})".format(viejo.pid))
        else:
            pcb.state = ESTADO_READY
            self._scheduler.add(pcb)

    def ejecutarSiRQNoEstaVacia(self, txt):     # para las interrupciones de KILL, IoIn y TIMEOUT
        if self._running is None and not self._scheduler.isEmpty():
            nextPCB = self._scheduler.getNext()    # getNext ya lo saca de la RQ
            self.ponerAEjecutar(nextPCB)
            log.logger.info(txt)

    def intentarCargar(self, path, priority):   # es para el kill, para que se fije si quedaron programas colgados en el new al no tener frames libres
        # devuelve True si pudo cargar el programa, False si no hay frames libres
        prg = self._fileSystem.obtenerPrgConPath(path)
        size = len(prg.instructions)
        paginas = (size + self._frameSize - 1) // self._frameSize
        frames = self._memoryManager.allocFrames(paginas)

        if frames is None:
            return False

        pcb = self._pcbTable.agregar(size, priority, path, ESTADO_READY)

        for pagina in range(paginas):
            pcb.pageTable[pagina] = frames[pagina]

        self._loader.load(prg, pcb)
        texto = "NEW - =========Ejecutado========="
        self.ejecutarSiCPUEstaIDLE(pcb, texto)

        return True

    def reintentarEspera(self):   # idem arriba, para el kill
        pendientes = self._colaDeEspera
        self._colaDeEspera = []
        for (path, priority) in pendientes:
            if not self.intentarCargar(path, priority):
                self._colaDeEspera.append((path, priority))

    def agregarAColaDeEspera(self, path, priority):
        self._colaDeEspera.append((path, priority))


# ============================= agregado del tp2 =======================================

class Loader():
    def __init__(self, frameSize):
        #self._baseDir = 0     vieja
        self._frameSize = frameSize

    def load(self, prg, pcb):
        for i in range(len(prg.instructions)):
            pagina = i // self._frameSize
            offset = i % self._frameSize
            frame = pcb.pageTable[pagina]
            HARDWARE.memory.write(frame * self._frameSize + offset, prg.instructions[i])

        # colocar en la memoria, siendo está dividida en paginas, según los frames libres que reciba (por parámetro o por pcb.pageTable) cada una de las instrucciones
        #por ejemplo: freeFrames[3, 2, 0] un programa con 12 instrucciones
            #siguiendo el índice en la lista de freeFrames, va colocando frame por frame las instrucciones y la cantidad de frameSize=5, tenemos por ejemplo
            # frame 3 ---> ins0, ins1, ins2, ins3, ins4
            # frame 2 ---> ins5, ins6, ins7, ins8, ins9
            # frame 0 ---> ins10, ins11

            # no nos interesa si los frames no son continuos, se van a colocar las instrucciones en cada frame dependiendo del pc en dónde empieza cada página


class Dispatcher():
    def __init__(self, kernel):
        self._kernel = kernel

    def load(self, pcb):
        HARDWARE.mmu.resetTLB()
        HARDWARE.mmu.limit = pcb.size - 1
        for pagina, frame in pcb.pageTable.items():
            HARDWARE.mmu.setPageFrame(pagina, frame)
        HARDWARE.cpu.pc = pcb.pc

    def save(self, pcb):
        pcb.pc = HARDWARE.cpu.pc
        HARDWARE.cpu.pc = -1


class PCBTable():
    def __init__(self):
        self._list = []
        self._nextPid = 0

    def agregar(self, size, priority, path, state):
        # OJO: state va con nombre, si no cae en el parametro "pc" del PCB
        pcb = PCB(self._nextPid, size, priority, path, state=state)
        self._list.append(pcb)
        self._nextPid += 1
        return pcb

    def buscarPorPID(self, pid):
        for pcb in self._list:
            if pcb.pid == pid:
                return pcb
        return None

    def isEmpty(self):
        return not self._list

    def todosTerminados(self):
        return all(pcb.state == ESTADO_TERMINATED for pcb in self._list)


class PCB():
    def __init__(self, id, size, priority, path, pc=0, state=ESTADO_NEW):
        self._state = state
        self._pid = id
        self._pc = pc
        #self._baseDir = baseDir
        self._size = size
        self._priority = priority
        self._priorityOriginal = priority    # para volver a ella cuando el pcb llega a ejecutar
        self._tickEnReady = 0                # tick desde el que espera en la RQ (para el aging)
        self._path = path
        self._pageTable = {}

    @property
    def pid(self):
        return self._pid

    @property
    def priority(self):
        return self._priority

    @property
    def pageTable(self):
        return self._pageTable

    @property
    def state(self):
        return self._state

    @state.setter
    def state(self, state):
        self._state = state

    @property
    def pc(self):
        return self._pc

    @pc.setter
    def pc(self, pc):
        self._pc = pc

    @property
    def size(self):
        return self._size

    def llegoAReady(self, tick):
        self._tickEnReady = tick

    def envejecer(self, ahora):
        # por cada TICKS_PARA_ENVEJECER ticks esperando, mejora 1 de prioridad 
        veces = (ahora - self._tickEnReady) // TICKS_PARA_ENVEJECER
        if veces > 0:
            self._priority = max(0, self._priority - veces)
            self._tickEnReady += veces * TICKS_PARA_ENVEJECER

    def restaurarPrioridad(self):
        self._priority = self._priorityOriginal


## ================= READY QUEUE + SCHEDULERS =================

class ReadyQueue():
    # diccionario {prioridad: [pcb, pcb, ...]}, nunca guarda listas vacias
    usaQuantum = False     # solo el round robin lo pone en True

    def __init__(self):
        self._readyQueue = {}

    def agregarEn(self, prio, pcb):
        if prio not in self._readyQueue:
            self._readyQueue[prio] = []
        self._readyQueue[prio].append(pcb)

    def add(self, pcb):
        self.agregarEn(pcb.priority, pcb)

    def isEmpty(self):
        return len(self._readyQueue) == 0

    def getNext(self):
        # devuelve (y SACA de la RQ) al primer pcb de la prioridad mas chica
        if self.isEmpty():
            return None
        prio = min(self._readyQueue)
        pcb = self._readyQueue[prio].pop(0)
        if len(self._readyQueue[prio]) == 0:
            del self._readyQueue[prio]
        return pcb

    def hayQueExpropiar(self, pcbNuevo, pcbRunning):
        return False


class FCFS(ReadyQueue):
    def add(self, pcb):
        # ignora la prioridad: todos van a la misma lista (clave 0), en orden de llegada
        self.agregarEn(0, pcb)


class PriorityNonPreemptive(ReadyQueue):
    def add(self, pcb):
        pcb.llegoAReady(HARDWARE.clock.currentTick)
        super().add(pcb)

    def getNext(self):
        self.aplicarAging()
        pcb = super().getNext()
        if pcb is not None:
            pcb.restaurarPrioridad()
        return pcb

    def aplicarAging(self):
        # saco todos los pcb, los envejezco y los vuelvo a meter en la lista de su prioridad nueva
        ahora = HARDWARE.clock.currentTick
        pcbs = []
        for lista in self._readyQueue.values():
            pcbs.extend(lista)
        self._readyQueue = {}
        for pcb in pcbs:
            pcb.envejecer(ahora)
            self.agregarEn(pcb.priority, pcb)


class PriorityPreemptive(PriorityNonPreemptive):
    def hayQueExpropiar(self, pcbNuevo, pcbRunning):
        return pcbRunning is not None and pcbNuevo.priority < pcbRunning.priority

class RoundRobin(FCFS):
    usaQuantum = True

    def __init__(self):
        super().__init__()
        HARDWARE.timer.quantum = QUANTUM_ROUND_ROBIN


class Gantt():
    def __init__(self):
        self._ticks = {}    # tick -> pid del que estaba en el CPU (None si estaba idle)

    def registrar(self, tick, pcb):
        if pcb is None:
            self._ticks[tick] = None
        else:
            self._ticks[tick] = pcb.pid

    def imprimir(self):
        if len(self._ticks) == 0:
            return
        ticks = sorted(self._ticks)
        pids = sorted(set(p for p in self._ticks.values() if p is not None))

        print("\n >>>>>>>>>>>Diagrama de Gantt<<<<<<<<<")
        print("tick  " + "".join(str(t).rjust(3) for t in ticks))
        for pid in pids:
            fila = ("pid " + str(pid)).ljust(6)
            for t in ticks:
                if self._ticks[t] == pid:
                    fila += "  -"
                else:
                    fila += "  ."
            print(fila)



# tiene el trabajo de administrar los frames de la memoria física, es decir, saber cuáles están libres, asignarlos (cuando se pide un lugar para guardar
# el programa en el NEW) y recuperarlos (cuando se libera la memoria ocupada por el proceso en el KILL) 
class MemoryManager():
    def __init__(self,cantFrames):
        #self._framesLibres = 0..cantFrames
        self._framesLibres = list(range(cantFrames))   # forma una list de [0, 1, 2, ..., n] frames disponibles

    def freeFrames(self):  #devuelve los numeros de frames libres
        return self._framesLibres

    def allocFrames(self, cantidad):    #asigna la cantidad de frames solicitada o devuelver None si no hay suficientes
        if cantidad > len(self._framesLibres):
            return None
        frames = self._framesLibres[:cantidad]
        self._framesLibres = self._framesLibres[cantidad:]
        return frames

    def liberarFrames(self, frames):        #libera los frames que se dejaron de usar gracias al KILL
        self._framesLibres.extend(frames)


class FileSystem():
    def __init__(self):
        self._archive = {}  #un dicc con clave (path) y valor (ins)

    def write(self, path, prg):
        if path not in self._archive:
            self._archive[path] = prg 
        else:
            log.logger.error("error en el Fyle System, ya existe un programa con el path "+path)

    def obtenerPrgConPath(self, path):
        if path in self._archive:    # para fijarnos que el prg a ingresar no esté ya guardado en el dicc, en caso q esté, devuelve None
            return self._archive[path]
        else:
            return None