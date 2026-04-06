#                      PARTE 1

# Ahora vamos a intentar ejecutar un lote (batch) de 3 programas
###################
#   prg1 = Program("prg1.exe", [ASM.CPU(2), ASM.IO(), ASM.CPU(3)])
#   prg2 = Program("prg2.exe", [ASM.CPU(4), ASM.IO(), ASM.CPU(1)])
#   prg3 = Program("prg3.exe", [ASM.CPU(3)])

#   batch = [prg1, prg2, prg3]
#   execute the program
#   kernel.executeBatch(batch)



#                      PARTE 2
#1. Entender las clases InterruptVector() y Clock() y poder explicar como funcionan
#   InterruptVector() --> es la clase que se encarga de recibir interrupciones y delegar su manejo al handler que le corresponda, 
#   según su tipo de interrupción. (el kernel a través del handler decidiría qué hacer específicamente)

#   Clock() -- > es la clase que genera los ticks del sistema y notifica a todos los componentes suscritos (como la CPU) en cada
#   tick, permitiendo que se ejecuten las acciones sincronizadas en el tiempo dado.

#2. Explicar cómo se llega a ejecutar KillInterruptionHandler.execute()
#   La ejecución de KillInterruptionHandler.execute() ocurre cuando la CPU detecta una instrucción EXIT durante su ciclo de 
#   ejecución. En ese momento, la CPU genera una interrupción de tipo #KILL, creando una instrucción IRQ y enviándolo al 
#   InterruptVector para que luego busque el handler registrado para ese tipo de interrupción y ejecuta su método execute().
#   En este caso, el KillInterruptionHandler maneja la finalización del programa y apaga el hardware mediante HARDWARE.switchOff().


#3. Una pequeña modificación. Vamos a hacer que nuestro SO reciba una lista de programas y los ejecute uno después de otro en el 
#   orden recibido.

# -

# Ahora vamos a intentar ejecutar un lote (batch) de 3 programas
###################
#  prg1 = Program("prg1.exe", [ASM.CPU(2), ASM.IO(), ASM.CPU(3)])
#  prg2 = Program("prg2.exe", [ASM.CPU(4), ASM.IO(), ASM.CPU(1)])
#  prg3 = Program("prg3.exe", [ASM.CPU(3)])

#  batch = [prg1, prg2, prg3]
# execute the program
#  kernel.executeBatch(batch)





