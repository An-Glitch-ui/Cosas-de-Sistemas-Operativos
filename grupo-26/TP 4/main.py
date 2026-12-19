from hardware import *
from so import *
import log


##
##  MAIN 
##
if __name__ == '__main__':
    log.setupLogger()
    log.logger.info('Starting emulator')

    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> DEFINIR TIPO DE SCHEDULER <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
    sch = SCHEDULER_FCFS
    #sch = SCHEDULER_PRIORITYNP
    #sch = SCHEDULER_PRIORITYP
    #sch = SCHEDULER_ROUND_ROBIN
    log.logger.info('====================== Usando el scheduler de: '+ sch+' ========================')

    ## setup our hardware and set memory size to 25 "cells"
    HARDWARE.setup(25)

    ## Switch on computer
    HARDWARE.switchOn()

    ## new create the Operative System Kernel
    # "booteamos" el sistema operativo
    kernel = Kernel(sch)


    # Ahora vamos a intentar ejecutar 3 programas a la vez
    ##################
    #prg1 = Program("prg1.exe", [ASM.CPU(2), ASM.IO(), ASM.CPU(3), ASM.IO(), ASM.CPU(2)])
    #prg2 = Program("prg2.exe", [ASM.CPU(7)])
    #prg3 = Program("prg3.exe", [ASM.CPU(4), ASM.IO(), ASM.CPU(1)])

    # execute all programs
    #kernel.run(prg1, 1)  ## 1 = prioridad del proceso
    #kernel.run(prg2, 2)  ## 2 = prioridad del proceso
    #kernel.run(prg3, 3)  ## 3 = prioridad del proceso

    # Ahora vamos a guardar los programas en el FileSystem
    ##################
    prg1 = Program("c:/prg1.exe",[ASM.CPU(2), ASM.IO(), ASM.CPU(3), ASM.IO(), ASM.CPU(2)])
    prg2 = Program("c:/prg2.exe",[ASM.CPU(7)])
    prg3 = Program("c:/prg3.exe",[ASM.CPU(4), ASM.IO(), ASM.CPU(1)])

    kernel._fileSystem.write("c:/prg1.exe", prg1)
    kernel._fileSystem.write("c:/prg2.exe", prg2)
    kernel._fileSystem.write("c:/prg3.exe", prg3)

    # ejecutamos los programas a partir de un “path” (con una prioridad x)
    kernel.run("c:/prg1.exe", 0) 
    kernel.run("c:/prg2.exe", 2)
    kernel.run("c:/prg3.exe", 5)



# PQ: 2 formas recomendadas de hacerlo  - lista de listas con un diccionario en donde la clave es la prioridad y en cada aging se van escalandos las listas 
#                                       - 
# agregar datos al PCB -----> prioridad_real
#                         |-> prioridad_artificial   
#                         |-> tiempo_ready >= 5 (depende vos lo que le quieras poner...)
# implementar el StatsInt-Handler --------> activarlo
#                                       |-> registrarlo en el IntVector
#
