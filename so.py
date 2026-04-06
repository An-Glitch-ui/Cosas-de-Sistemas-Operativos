#!/usr/bin/env python

from hardware import *
import log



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


## emulates the  Interruptions Handlers          - clase para manejar interrupciones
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
        log.logger.info(" Program Finished ")
        # por ahora apagamos el hardware porque estamos ejecutando un solo programa
        # HARDWARE.switchOff()        afuera
        if self.kernel.hasNext():                      # sacando el comando que apaga la máquina dsp de que termine de correr un programa,
            next_program = self.kernel.nextProgram()   # se pone un if para verificar que todos los programas en el batch funcionen, si llega
            self.kernel.run(next_program)              # el caso en el que no haya más prgs, ahí recién se apaga
        #    log.logger.info(f"Loading next program: {next_program.name}")     #para que loggee en la pantalla que está haciendo...no funciona

        else: 
            HARDWARE.switchOff()


# emulates the core of an Operative System
class Kernel():

    def __init__(self):
        ## setup interruption handlers
        killHandler = KillInterruptionHandler(self)
        HARDWARE.interruptVector.register(KILL_INTERRUPTION_TYPE, killHandler)

        # 2 atributos nuevos:
        self._programs = []   # indica los programas asignados (empezando por vacío)
        self._current = 0     # el "dedo" (current) que apunta a a cada programa en el batch



    def load_program(self, program):
        # loads the program in main memory
        progSize = len(program.instructions)
        for index in range(0, progSize):
            inst = program.instructions[index]
            HARDWARE.memory.write(index, inst)

    ## emulates a "system call" for programs execution
    def run(self, program):
        self.load_program(program)
        log.logger.info("\n Executing program: {name}".format(name=program.name))
        log.logger.info(HARDWARE)

        # set CPU program counter at program's first intruction
        HARDWARE.cpu.pc = 0


    def __repr__(self):
        return "Kernel "
    
    def executeBatch(self, batch):    #nuevo método para ejecutar varios programas en una lista (ó batch)
        self._programs = batch          # para ver
        self._current = 0               # para identificar la posición en la que va el bucle, empieza inicialmente en la posición 0 del batch
        
        first_program = self._programs[self._current]
        self.run(first_program)

    def hasNext(self):                #nuevo método para saber si hay siguiente programa
        return self._current < len(self._programs) - 1

    def nextProgram(self):            #nuevo método para "decir" el siguiente programa
        self._current += 1
        return self._programs[self._current]
