# Grupo 26 - Andrea Frank
### Ejercicios de la parte 2 del TP 'con-interrupciones'
#
## 1. Entender las clases InterruptVector() y Clock() y poder explicar como funcionan
- clase InterruptVector(): encargado de registrar todas las interrupciones que se hacen por IRQ en una tabla (diccionario), además de mostrar en pantalla información de la interrupción dada y ejecutarla mediante la función execute(irq)
#
#
- clase Clock(): encargado de realizar los ticks con los que se van a sincronizar todos los componentes del SO para que todos se ejecuten según un tiempo exacto
#
## 2.Explicar cómo se llega a ejecutar KillInterruptionHandler.execute()
#### Cuando se está corriendo un proceso mediante los ticks, cada uno hace 3 cosas: fetch (leer de memoria una instrucción según PC), decode (nada) y execute, en donde este último es quien tiene que identificar si la instrucción leída no es EXIT, en caso de que no lo sea logea/muestra en pantalla info de la instrucción + PC y sigue con los ticks, en caso contrario, si la instrucción es EXIT se crea un IRQ para una interrupción de #KILL y se la ejecuta en la clase InterruptVector(). Para ejecutarla se llama a la clase de KillInterruptionHandler.execute(), quien se encarga de ejecutar la instrucción de EXIT (#KILL) apagando el hardware, si y solo si no hay más programas en el batch para seguir ejecutando.
