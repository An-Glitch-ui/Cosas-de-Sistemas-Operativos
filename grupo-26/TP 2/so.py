#!/usr/bin/env python

from hardware import *
import log

## como en hardware.py, se dan a conocer los 5 estados que el kernel va a manejar
ESTADO_NEW = "#NEW"
ESTADO_READY = "#READY"
ESTADO_WAITING = "#WAITING"
ESTADO_RUNNING = "#RUNNING"
ESTADO_TERMINATED = "#TERMINATED"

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
            ## pop(): extracts (deletes and return) the first element in queue
            pair = self._waiting_queue.pop(0)
            #print(pair)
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
    #def execute(self, irq):
    #    log.logger.info(" Program Finished ")
    #    HARDWARE.cpu.pc = -1  ## dejamos el CPU IDLE
    def execute(self, irq):
        pcb = self.kernel.running
        if pcb is None:
            return    #natzing
        pcb.state = ESTADO_TERMINATED
        self.kernel.dispatcher.save(pcb)
        #self.kernel._running = PCBTable.nextPCB() #None
        self.kernel.running = None
        texto = "KILL - =========Ejecutado========="
        self.kernel.ejecutarSiRQNoEstaVacia(pcb, texto)
        # lo de abajo es porque entra en noop sino :P
        #####if all (   # esto devuelve true si todos cumplen la condición, si encuentra uno q no está terminado, devuelve 'false' y la maquina sigue funcionando
        #####    proceso._state == ESTADO_TERMINATED      #es como el lista.all({c => c.condicionBooleana()}) de objetos, pero acá está mezclado con un if
        #####    for proceso in self.kernel._pcbTable._list
        #####):
        if self.kernel.pcbTable.todosTerminados():
            HARDWARE.switchOff()

        #if not self.kernel._readyQueue.isEmpty():
        #            nextPCB = self.kernel._readyQueue.nextPCB()
        #            self.kernel._dispatcher.load(pcb)
        #            nextPCB.state = ESTADO_RUNNING
        #            self.kernel._running = nextPCB
        #else:
            #HARDWARE.switchOff()  #por si empieza a hacer noop

class NewInterruptionHandler(AbstractInterruptionHandler):
    def execute(self, irq):
        program = irq.parameters
        baseDir = self.kernel.loader.load(program)
        size = len(program.instructions)
        #pcb = self.kernel._pcbTable.devolverElPCB(baseDir, size)
        pcb = self.kernel.pcbTable.agregar(baseDir, size)
        texto = "NEW - =========Ejecutado========="
        self.kernel.ejecutarSiCPUEstaIDLE(pcb, texto)     #podría ser un mejor nombre

        #if self.kernel._running == None:
        #    self.kernel._dispatcher.load(pcb)
        #    pcb.state = ESTADO_RUNNING
        #    self.kernel._running = pcb
        #    log.logger.info("NEW ejecutado")
        #else:
        #    pcb.state = ESTADO_READY
        #    self.kernel._readyQueue.add(pcb)

class IoInInterruptionHandler(AbstractInterruptionHandler):
    #def execute(self, irq):
    #    operation = irq.parameters
    #    pcb = {'pc': HARDWARE.cpu.pc} # porque hacemos esto ???
    #    HARDWARE.cpu.pc = -1   ## dejamos el CPU IDLE
    #    self.kernel.ioDeviceController.runOperation(pcb, operation)
    #    log.logger.info(self.kernel.ioDeviceController)
    def execute(self, irq):
        #operation = irq.parameters
        pcb = self.kernel.running
        if pcb is None:
            return
        #self.kernel.ioDeviceController.runOperation(pcb, operation)
        pcb.state = ESTADO_WAITING
        self.kernel.dispatcher.save(pcb)
        self.kernel.running = None
        self.kernel.ioDeviceController.runOperation(pcb, irq.parameters)
        texto = "IoIn - =========Ejecutado========="
        self.kernel.ejecutarSiRQNoEstaVacia(pcb, texto)

        #if not self.kernel._readyQueue.isEmpty():
        #    nextPCB = self.kernel._readyQueue.nextPCB()
        #    self.kernel._dispatcher.load(pcb)
        #    nextPCB.state = ESTADO_RUNNING
        #    self.kernel._running = nextPCB


class IoOutInterruptionHandler(AbstractInterruptionHandler):
    #def execute(self, irq):
    #    pcb = self.kernel.ioDeviceController.getFinishedPCB()
    #    HARDWARE.cpu.pc = pcb['pc']
    #    log.logger.info(self.kernel.ioDeviceController)
    def execute(self, irq):
        pcb = self.kernel.ioDeviceController.getFinishedPCB()
        log.logger.info(self.kernel.ioDeviceController)
        texto = "IO_OUT - =========Ejecutado========="
        self.kernel.ejecutarSiCPUEstaIDLE(pcb, texto)

        #if self.kernel._running == None:
        #    self.kernel._dispatcher.load(pcb)
        #    pcb.state = ESTADO_RUNNING
        #    self.kernel._running = pcb 
        #    log.logger.info("IO_OUT - ejecutado")
        #else:
        #    self.kernel._readyQueue.add(pcb) 
        #    pcb.state = ESTADO_READY



# emulates the core of an Operative System
class Kernel():

    def __init__(self):
        ## setup interruption handlers
        killHandler = KillInterruptionHandler(self)
        HARDWARE.interruptVector.register(KILL_INTERRUPTION_TYPE, killHandler)

        ioInHandler = IoInInterruptionHandler(self)
        HARDWARE.interruptVector.register(IO_IN_INTERRUPTION_TYPE, ioInHandler)

        ioOutHandler = IoOutInterruptionHandler(self)
        HARDWARE.interruptVector.register(IO_OUT_INTERRUPTION_TYPE, ioOutHandler)

        newHandler = NewInterruptionHandler(self)
        HARDWARE.interruptVector.register(NEW_INTERRUPTION_TYPE, newHandler)     # se agregó la interrupción que faltaba para que la conozca

        ## controls the Hardware's I/O Device
        self._ioDeviceController = IoDeviceController(HARDWARE.ioDevice)



        #self._dispatcher = Dispatcher()
        self._dispatcher = Dispatcher(self)
        self._loader = Loader()
        self._pcbTable = PCBTable()
        self._readyQueue = ReadyQueue()
        self._running = None




    @property
    def ioDeviceController(self):
        return self._ioDeviceController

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

    # def load_program(self, program):
    #     # loads the program in main memory
    #     progSize = len(program.instructions)
    #     for index in range(0, progSize):
    #         inst = program.instructions[index]
    #         HARDWARE.memory.write(index, inst)

    ## emulates a "system call" for programs execution
    def run(self, program):
        #self.load_program(program)     para que run se dedique a runear y no a cargar los programas a la memoria
        newIRQ = IRQ(NEW_INTERRUPTION_TYPE, program)
        HARDWARE.interruptVector.handle(newIRQ)
        log.logger.info("\n Executing program: {name}".format(name=program.name))
        log.logger.info(HARDWARE)

        # set CPU program counter at program's first intruction
        #HARDWARE.cpu.pc = 0


    def __repr__(self):
        return "Kernel "

    def ejecutarSiCPUEstaIDLE(self, pcb, txt):     # para las interrupciones de NEW y IoOut
        if self._running is None:
            pcb.state = ESTADO_RUNNING
            self._dispatcher.load(pcb)
            self._running = pcb
            log.logger.info(txt)
        else:
            pcb.state = ESTADO_READY
            self._readyQueue.add(pcb)

    def ejecutarSiRQNoEstaVacia(self, pcb, txt):     # para las interrupciones de KILL y IoIn
        if self._running is None and not self._readyQueue.isEmpty():
            nextPCB = self._readyQueue.first()
            self._readyQueue.remove(nextPCB)
            nextPCB.state = ESTADO_RUNNING
            self._dispatcher.load(nextPCB)
            self._running = nextPCB
            log.logger.info(txt)

# ============================= agregado del tp2 =======================================

class Loader():
    #@property       # property para evitar tener que crear el setter y getter para el el pc que se tiene que devolver (el del que se supone que tiene que decir: 'eu, a partir de acá hay celdas en memoria disponble para que escribas tu programa')
    def __init__(self):
        self._baseDir = 0        

    def load(self, program):              
        baseDir = self._baseDir

        for ins in program.instructions: 
            HARDWARE.memory.write(self._baseDir, ins)
            self._baseDir += 1       

        return baseDir                      

class Dispatcher():
    #def __init__(self):
    #    self._readyQueue = ReadyQueue
    #    #self._waitingQueue = WaitingQueue     # no, ya hay una waiting queue en la clase de IODeviceController()
    #    self._kernel = Kernel
    #    self._pcbTable = PCBTable
    def __init__(self, kernel):
        self._kernel = kernel

    def mandarAEjecutar(self, pcb):
        self.load(pcb)

    def load(self, pcb):
        HARDWARE.mmu.baseDir = pcb.baseDir
        HARDWARE.mmu.limit = pcb.size - 1
        HARDWARE.cpu.pc = pcb.pc

    def save(self, pcb):
        pcb.pc = HARDWARE.cpu.pc
        HARDWARE.cpu.pc = -1

    def execute(self):
        if HARDWARE.cpu.pc == -1:
            self._kernel.ejecutarSiRQNoEstaVacia(None)

class PCBTable():
    def __init__(self):
        self._list = []
        self._nextPid = 0

    def agregar(self, baseDir, size):
        pcb = PCB(self._nextPid, baseDir, size)
        self._list.append(pcb)
        self._nextPid += 1
        return pcb

    #def nextPCB(self):    #se usará? wk..
    #    return self._list[0]

    def buscarPorPID(self, pid):
        for pcb in self._list:
            if pcb._pid==pid:
                return pcb
        return None

    def todosTerminados(self):
        return all(pcb.state == ESTADO_TERMINATED for pcb in self._list)

class PCB():
    def __init__(self, id, baseDir, size, pc=0):
        self._state = ESTADO_NEW  #None
        self._pid = id
        self._pc = pc
        self._baseDir = baseDir
        #self._path = "null.exe"
        self._size = size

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

    #def pcb(self):
    #    pcb = {self._estadoDelProceso, self._pid, self._pc, self._baseDir, self._size}#, self._path}
    #    return pcb

    #return self._pcb()

class ReadyQueue():
    def __init__(self):
        self._readyQueue = []

    def add(self, pcb):
        self._readyQueue.append(pcb)

    def remove(self, pcb):
        self._readyQueue.remove(pcb)

    def isEmpty(self):
        return len(self._readyQueue) == 0

    def first(self):
        return self._readyQueue[0]

