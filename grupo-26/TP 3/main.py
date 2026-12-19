from hardware import *
from so import *
import log


##
##  MAIN 
##
if __name__ == '__main__':
    log.setupLogger()
    log.logger.info('Starting emulator')
    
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


    ####### nope -> kernel = Kernel(SCHEDULER_FCFS)        # era más fácil pasarle por parámetro el tipo de scheduler que definir una función innecesaria :P
    ####### nope -> kernel = Kernel(SCHEDULER_PRIORITYP)
    ####### nope -> kernel = Kernel(SCHEDULER_PRIORITYNP)
    ####### nope -> kernel = Kernel(SCHEDULER_ROUND_ROBIN)


    # Ahora vamos a intentar ejecutar 3 programas a la vez
    ##################
    prg1 = Program("prg1.exe", [ASM.CPU(2), ASM.IO(), ASM.CPU(3), ASM.IO(), ASM.CPU(2)])
    prg2 = Program("prg2.exe", [ASM.CPU(7)])
    prg3 = Program("prg3.exe", [ASM.CPU(4), ASM.IO(), ASM.CPU(1)])

    # execute all programs
    kernel.run(prg1, 1)  ## 1 = prioridad del proceso
    kernel.run(prg2, 2)  ## 2 = prioridad del proceso
    kernel.run(prg3, 3)  ## 3 = prioridad del proceso



# PQ: 2 formas recomendadas de hacerlo  - lista de listas con un diccionario en donde la clave es la prioridad y en cada aging se van escalandos las listas 
#                                       - 
# agregar datos al PCB -----> prioridad_real
#                         |-> prioridad_artificial   
#                         |-> tiempo_ready >= 5 (depende vos lo que le quieras poner...)
# implementar el StatsInt-Handler --------> activarlo
#                                       |-> registrarlo en el IntVector
#
