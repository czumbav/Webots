"""Trazas de decisiones y entrenamiento. No realiza sorteos adicionales."""
from modelo import (ACCIONES, calcular, entrenar, ALFA, GAMMA, COSTE, FACTOR,
                    CASTIGO, PREMIO_P, PREMIO_E)
import csv, sys
import formato as fmt

def escritor(f,datos):
    w=csv.DictWriter(f,fieldnames=list(datos),delimiter=';')
    w.writeheader()
    return w

class Registro:
    def __init__(self,ruta,clave,sem,limite):
        self.ruta=ruta
        self.log=ruta.with_suffix('.log').open('w',encoding='utf-8')
        self.q=None
        self.totales=dict(coste=0.,progreso=0.,castigo=0.,recogida=0.,entrega=0.)
        self.clave,self.limite=clave,limite
        self.modo=next((a[4:] for a in sys.argv[1:] if a.startswith('log=')), 'tabla')
        politica='Q-learning' if clave=='QL' else 'Aleatoria'
        self.escribir(fmt.titulo(f'AGV-01   |   {clave}   |   {politica}   |   Semilla {sem}'),
            f'Hasta {limite} pasos | Inicio (0, 0) | Recogida (2, 1) | Despacho (8, 5)',
            'Progreso = 0,25 x (distancia anterior - distancia posterior).',
            'Recompensa = coste + progreso + penalización + recogida + entrega.',
            'Retorno = suma de las recompensas, sin descuento.',
            f'Archivos en resultados/   |   {ruta.stem}')
        self.escribir('Vista de consola: '+self.modo.upper()+'   |   Registro completo en resultados/')
        if self.modo=='tabla':
            self.escribir('Distancia en celdas antes y después. Bono por recogida o entrega. Retorno = suma de recompensas.')
        if clave=='QL':
            self.aprender(sem)
        else:
            self.escribir('Cada dirección tiene un 25 % de probabilidad, incluso si está bloqueada.')

    def escribir(self,*lineas,consola=None):
        texto='\n'.join(lineas)
        salida=texto if consola is None else '\n'.join(consola)
        if not salida:
            print(texto,file=self.log,flush=True)
            return
        try:
            print(salida,flush=True)
        except UnicodeEncodeError:
            print(salida.encode('ascii','replace').decode(),flush=True)
        print(texto,file=self.log,flush=True)

    def aprender(self,sem):
        # controllerArgs opcional: entrenamiento=1, entrenamiento=2000 o entrenamiento=todo
        modo=next((x.split('=',1)[1] for x in sys.argv[1:] if x.startswith('entrenamiento=')),'muestra')
        if modo not in ('todo','muestra') and not (modo.isdecimal() and 1<=int(modo)<=2000):
            self.escribir('Argumento de entrenamiento no valido. Se usara la muestra.')
            modo='muestra'
        self.escribir(f'Entrenamiento de 2000 episodios   |   Alfa 0,20   |   Gamma 0,95', f'Consola de entrenamiento   |   {modo}',
                      'Se guardan todas las actualizaciones en el CSV de entrenamiento.')
        w=None
        with self.ruta.with_suffix('.entrenamiento.csv').open('w',encoding='utf-8-sig',newline='') as f:
            def observar(d):
                nonlocal w
                if w is None:w=escritor(f,d)
                w.writerow(d)
                ep,t=d['episodio'],d['paso']
                if modo=='todo' or modo==str(ep) or (modo=='muestra' and ((ep==1 and t<=3) or (ep in (500,1000,1500,2000) and t==1))):
                    self.escribir(*fmt.entrenamiento(d),consola=None if modo!='muestra' or self.modo=='detalle' else [])
            self.q=entrenar(sem,registrar=observar)
        self.escribir('',fmt.titulo('EVALUACIÓN   |   TABLA Q FIJA'), 'Se elige el mayor Q. Desempate por orden Norte, Este, Sur y Oeste.')

    def paso(self,j):
        s=(j['x'],j['y'],j['carga'])
        a=ACCIONES.index(j['accion'])
        nuevo,r,evento,fin,d=calcular(s,a)
        assert nuevo==(j['x2'],j['y2'],j['carga2']) and r==j['r']
        for k in self.totales:self.totales[k]+=d[k]
        valores=self.q[s] if self.q is not None else ['']*4
        bloque=fmt.paso_detallado(self.clave,self.limite,j,d,valores if self.q is not None else None)
        cabecera=(j['t']-1)%8==0
        if self.modo=='compacto':
            corto=fmt.fila_compacta(j,cabecera)
        elif self.modo=='detalle':
            corto=None
        else:
            corto=fmt.tabla_ancha(self.clave,j,d,None if self.q is None else valores,cabecera)
        self.escribir(*bloque,consola=corto)
        return dict(d,G_previo=round(j['G']-r,2),factor=FACTOR,
                    prob_accion=.25 if self.q is None else 1.,
                    **dict(zip(['Q_N','Q_E','Q_S','Q_O'],valores)))

    def resumen(self,hist):
        self.escribir(*fmt.resumen(self.clave,hist,self.totales),consola=None if self.modo=="detalle" else fmt.resumen_corto(self.clave,hist,self.totales))
