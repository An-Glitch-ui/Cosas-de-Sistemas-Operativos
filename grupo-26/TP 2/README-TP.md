#### 1: Describir como funciona el MMU y que datos necesitamos para correr un proceso
El único trabajo de la MMU es traducir/transformar las direcciones lógicas (relativas) en direcciones físicas (absolutas) para que la cpu pueda fetchear las instrucciones en la memoria. 
Los datos que se necesitan para correr un proceso son el PC (que indica en qué parte de la memoria inicia o se sigue corriendo el programa) y la dirección base que es en qué parte de la memoria fue colocado el programa, y en donde la suma de ambos dará como resultado la dirección física de una instrucción X en ubicada en memoria.


#### 2: Entender las clases IoDeviceController, PrinterIODevice y poder explicar como funcionan
IoDeviceController: es quien ejecuta y da por terminada las 2 instrucciones de entrada y salida con la función 'runOperation' y 'getFinishedPCB'respectivamente. En el primer caso, se ejecuta una instrucción de I si y solo si hay instrucciones esperando en la waiting queue y, además, la cpu = -1 (idle/desocupada/ociosa)

PrinterUODevice: solamente se encarga de simular la instrucción de I/O 

#### 3: Explicar cómo se llegan a ejecutar IoInInterruptionHandler.execute() y  IoOutInterruptionHandler.execute()
IoInterruptionHandler.execute(): Cuando se ejecuta una instrucción de IoIn en HARDWARE.cpu.tick(), se crea una IRQ de #IoIn que usará el execute() del handler que maneja ese tipo de instrucción

IoOutInterruptionHandler.execute(): Cuando se ejecuta una instrucción de IoIn en HARDWARE.cpu.tick(), la CPU detecta que la instrucción es de tipo IoIn, crea una IRQ de tipo #IO_IN y la envía al InterruptVector, que ejecuta el IoInInterruptionHandler.execute() correspondiente y cuando el dispositivo de E/S termina de realizar la operación solicitada, genera una IRQ de tipo #IO_OUT y la envía al InterruptVector, que ejecuta el IoOutInterruptionHandler.execute(). Este handler obtiene el PCB cuya operación terminó mediante el IoDeviceController

#### 4:    Hagamos un pequeño ejercicio (sin codificarlo):
#### 4.1: Que esta haciendo el CPU mientras se ejecuta una operación de I/O??


#### 4.2: Si la ejecucion de una operacion de I/O (en un device) tarda 3 "ticks", cuantos ticks necesitamos para ejecuar el siguiente batch?? Cómo podemos mejorarlo?? --(tener en cuenta que en el emulador consumimos 1 tick para mandar a ejecutar la operacion a I/O)
    prg1 = Program("prg1.exe", [ASM.CPU(2), ASM.IO(), ASM.CPU(3), ASM.IO(), ASM.CPU(2)])

    prg2 = Program("prg2.exe", [ASM.CPU(4), ASM.IO(), ASM.CPU(1)])

    prg3 = Program("prg3.exe", [ASM.CPU(3)])

Para el batch anterior se necesitan 9 ticks para ejecutar una instrucción de I/O

#### 5: Hay que tener en cuenta que los procesos se van a intentar ejecutar todos juntos ("concurrencia"), pero como solo tenemos un solo CPU, vamos a tener que administrar su uso de forma óptima. Como el S.O. es una "maquina de estados", donde las cosas "pasan" cada vez que se levanta una interrupcion (IRQ) vamos a tener que programar las 4 interrupciones que conocemos:
    -Cuando se crea un proceso (#NEW) se debe intentar hacerlo correr en la CPU, pero si la CPU ya esta ocupada, debemos mantenerlo en la cola de Ready.
    -Cuando un proceso entre en I/O (#IO_IN), debemos cambiar el proceso corriendo en CPU ("running") por otro, para optimizar el uso de CPU
    -Cuando un proceso sale en I/O (#IO_OUT), se debe intentar hacerlo correr en la CPU, pero si la CPU ya esta ocupada, debemos mantenerlo en la cola de Ready.
    -Cuando un proceso termina (#KILL), debemos cambiar el proceso corriendo en CPU ("running") por otro, para optimizar el uso de CPU




