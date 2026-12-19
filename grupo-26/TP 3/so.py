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

        # si ya terminaron todos los procesos, imprimimos el gantt y apagamos
        ####if all(proceso.state == ESTADO_TERMINATED for proceso 
        ####        in self.kernel._pcbTable._list):
        ####            self.kernel._gantt.imprimir()
        ####            HARDWARE.switchOff()
        if self.kernel.pcbTable.todosTerminados():
            self.kernel.gantt.imprimir()
            HARDWARE.switchOff()


class NewInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        parameters = irq.parameters
        program = parameters['program']
        priority = parameters['priority']
        baseDir = self.kernel.loader.load(program)
        size = len(program.instructions)
        pcb = self.kernel.pcbTable.agregar(baseDir, size, priority, state=ESTADO_READY)
        texto = "NEW - =========Ejecutado========="
        self.kernel.ejecutarSiCPUEstaIDLE(pcb, texto)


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
    def __init__(self, tipo_scheduler):
        ## controls the Hardware's I/O Device
        self._ioDeviceController = IoDeviceController(HARDWARE.ioDevice)

        self._dispatcher = Dispatcher(self)
        self._loader = Loader()
        self._pcbTable = PCBTable()
        self._running = None
        self._gantt = Gantt()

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
    def scheduler(self):
        return self._scheduler

    @property
    def dispatcher(self):
        return self._dispatcher

    @property
    def loader(self):
        return self._loader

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
    def run(self, program, prioridad):
        parameters = {'program': program, 'priority': prioridad}
        newIRQ = IRQ(NEW_INTERRUPTION_TYPE, parameters)
        HARDWARE.interruptVector.handle(newIRQ)
        log.logger.info("\n Executing program: {name}".format(name=program.name))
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
            ##log.logger.info(txt + " (expropió al pcb {0})".format(viejo.pid))
            log.logger.info(f"{txt} (expropió al pcb {viejo.pid})")
        else:
            pcb.state = ESTADO_READY
            self._scheduler.add(pcb)

    def ejecutarSiRQNoEstaVacia(self, txt):     # para las interrupciones de KILL, IoIn y TIMEOUT
        if self._running is None and not self._scheduler.isEmpty():
            nextPCB = self._scheduler.getNext()    # getNext ya lo saca de la RQ
            self.ponerAEjecutar(nextPCB)
            log.logger.info(txt)


# ============================= agregado del tp2 =======================================

class Loader():
    def __init__(self):
        self._baseDir = 0

    def load(self, program):
        baseDir = self._baseDir

        for ins in program.instructions:
            HARDWARE.memory.write(self._baseDir, ins)
            self._baseDir += 1

        return baseDir


class Dispatcher():
    def __init__(self, kernel):
        self._kernel = kernel

    def load(self, pcb):
        HARDWARE.mmu.baseDir = pcb.baseDir
        HARDWARE.mmu.limit = pcb.size - 1
        HARDWARE.cpu.pc = pcb.pc

    def save(self, pcb):
        pcb.pc = HARDWARE.cpu.pc
        HARDWARE.cpu.pc = -1


class PCBTable():
    def __init__(self):
        self._list = []
        self._nextPid = 0

    def agregar(self, baseDir, size, priority, state):
        # OJO: state va con nombre, si no cae en el parametro "pc" del PCB
        pcb = PCB(self._nextPid, baseDir, size, priority, state=state)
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
    def __init__(self, id, baseDir, size, priority, pc=0, state=ESTADO_NEW):
        self._state = state
        self._pid = id
        self._pc = pc
        self._baseDir = baseDir
        self._size = size
        self._priority = priority
        self._priorityOriginal = priority    # para volver a ella cuando el pcb llega a ejecutar
        self._tickEnReady = 0                # tick desde el que espera en la RQ (para el aging)

    @property
    def pid(self):
        return self._pid

    @property
    def priority(self):
        return self._priority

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
    def baseDir(self):
        return self._baseDir

    @property
    def size(self):
        return self._size

    def llegoAReady(self, tick):
        self._tickEnReady = tick

    def envejecer(self, ahora):
        # por cada TICKS_PARA_ENVEJECER ticks esperando, mejora 1 de prioridad (1 es la mejor)
        veces = (ahora - self._tickEnReady) // TICKS_PARA_ENVEJECER
        if veces > 0:
            self._priority = max(1, self._priority - veces)
            self._tickEnReady += veces * TICKS_PARA_ENVEJECER

    def restaurarPrioridad(self):
        self._priority = self._priorityOriginal


## ================= READY QUEUE + SCHEDULERS =================

#### La clase base de los schedulers se llama ReadyQueue (acá); como también decide expropiación y quantum, Scheduler sería un nombre más representativo.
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
